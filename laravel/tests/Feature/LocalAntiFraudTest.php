<?php
namespace Tests\Feature;
use App\Models\{Entity,ScanResult,User};
use App\Services\Directory\DirectoryRecords;
use App\Services\Web\FraudAdvice;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\Http;
use Tests\TestCase;
class LocalAntiFraudTest extends TestCase
{
 protected function setUp():void { parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests(); }
 private function callFixture(string $level='potential_threat'):array {return ['scan_type'=>'vishing','threat_level'=>$level,'summary'=>'Guidance, not caller verification.','summary_ar'=>'إرشاد وليس تحققًا من المتصل.','evidence'=>[['signal'=>'call_otp','source'=>'Synthetic HTTP fixture','explanation'=>['ar'=>'أُبلغ عن طلب رمز.','en'=>'A code request was reported.']]],'indicators'=>[],'details'=>['analysis_status'=>'ok','entity_sector'=>'bank','money_lost'=>true]];}
 private function admin():User {config(['amanlink.admin_email'=>'fraud-admin@example.test']);$u=User::create(['name'=>'Admin','email'=>'fraud-admin@example.test','provider'=>'google']);$u->forceFill(['email_verified_at'=>now()])->save();return $u;}
 public function test_public_call_form_is_categorical_arabic_and_collects_no_secrets():void {
  $this->get('/call?lang=ar')->assertOk()->assertSee('تقييم مكالمة مشبوهة')->assertSee('<fieldset',false)->assertSee('dir="rtl"',false)->assertDontSee('name="password"',false)->assertDontSee('name="phone"',false);
  $this->post('/call',['sector'=>'bank','asks'=>['not-valid'],'pressure'=>'none','password'=>'PRIVATE'])->assertSessionHasErrors('asks.0')->assertSessionMissing('_old_input.password');
 }
 public function test_call_risk_advice_bank_first_and_no_persistence_or_external_consent():void {
  Http::fake(['*'=>Http::response($this->callFixture())]);
  $this->post('/call',['sector'=>'bank','asks'=>['otp'],'pressure'=>'urgent','money_lost'=>1])->assertOk()->assertSee('data-never-ask',false)->assertSee('data-bank-first',false)->assertSee('data-fraud-read',false)->assertSee('Cyber Crime Unit')->assertHeader('Cache-Control','no-store, private');
  $this->assertSame(0,ScanResult::count());
  Http::assertSent(fn($r)=>str_ends_with($r->url(),'/scan/vishing') && $r['asks']===['otp'] && !isset($r['user_consent']));
 }
 public function test_every_result_panel_varies_by_severity_and_structured_bank_context():void {
  $service=app(FraudAdvice::class);$red=$service->forResult($this->callFixture());$yellow=$service->forResult($this->callFixture('use_caution'));
  $this->assertNotSame($red['steps'][0],$yellow['steps'][0]);$this->assertTrue($red['show_banner']);
  $fixture=$this->callFixture();$fixture['scan_type']='file';$this->assertSame(__('fraud.steps.file'),$service->forResult($fixture)['steps'][0]);
  $fixture['scan_type']='breach';$this->assertSame(__('fraud.steps.breach'),$service->forResult($fixture)['steps'][0]);
  $fixture=['threat_level'=>'no_warning','details'=>['local_packs'=>['sectors'=>['telecom']]]];
  $this->assertTrue($service->forResult($fixture)['show_banner']);
  $this->assertSame([],$red['reporting']);$this->assertFalse($red['psd_available']);
 }
 public function test_bank_lookup_excludes_draft_phones_and_never_authenticates_the_caller():void {
  $admin=$this->admin();$records=app(DirectoryRecords::class);
  $bank=$records->saveEntity(['name_ar'=>'بنك اختبار','name_en'=>'Fixture Bank','type'=>'bank','country'=>'JO','scope'=>'local','source_kind'=>'official_site','source_url'=>'https://bank.example.org/']);
  $records->saveChild($bank,'domains',['domain'=>'bank.example.org','kind'=>'website','source_url'=>'https://bank.example.org/']);
  $records->saveChild($bank,'phones',['number'=>'+96265550123','purpose'=>'support','source_url'=>'https://bank.example.org/']);
  $this->assertSame([],app(FraudAdvice::class)->forResult($this->callFixture(),$bank->id)['banks']);
  $records->verify($bank,$admin);
  $this->assertSame('+96265550123',app(FraudAdvice::class)->forResult($this->callFixture(),$bank->id)['banks'][0]['number']);
 }
 public function test_reviewed_reporting_import_keeps_psd_unpublished_and_never_renews_dates():void {
  \Carbon\Carbon::setTestNow(\Carbon\Carbon::parse('2026-11-13 12:00:00','Asia/Amman'));
  try {
   $this->admin();app(\Database\Seeders\AntiFraudReportingSeeder::class)->run();
   $this->assertSame('verified',Entity::where('seed_key','report-trc')->firstOrFail()->status);
   $this->assertNotSame('verified',Entity::where('seed_key','report-psd')->firstOrFail()->status);
   $advice=app(FraudAdvice::class)->forResult($this->callFixture());$this->assertNotEmpty($advice['reporting']);$this->assertFalse($advice['psd_available']);
   $before=Entity::where('seed_key','report-trc')->first()->verified_at->toIso8601String();
   \Carbon\Carbon::setTestNow(now()->addDays(1));app(\Database\Seeders\AntiFraudReportingSeeder::class)->run();
   $this->assertSame($before,Entity::where('seed_key','report-trc')->first()->verified_at->toIso8601String());
  } finally { \Carbon\Carbon::setTestNow(); }
 }
}
