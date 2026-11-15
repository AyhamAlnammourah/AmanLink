<?php
namespace Tests\Feature;
use App\Models\{User,ScanResult,ConsentLog};
use App\Services\Scan\{Detector,DetectionResult,UniversalScan};
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\{Http,DB,Log};
use Tests\TestCase;

final class UniversalScanTest extends TestCase {
 protected function setUp():void {parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();}
 private function user(string $email='auto@example.test'):User {$u=User::create(['name'=>'Synthetic smart scan user','email'=>$email]);$u->forceFill(['scan_credits'=>100,'daily_scan_limit'=>100])->save();return $u;}
 private function probe(array $extra=[]):array {return array_replace(['kind'=>'Unknown','mime'=>'application/octet-stream','executable'=>false,'extensions'=>[],'unknown'=>true,'image'=>false,'structure_mismatch'=>false,'archive_limited'=>false,'reject_archive'=>false,'text'=>'','payloads'=>[],'ocr_status'=>'not_applicable','qr_status'=>'not_applicable','coverage_limited'=>false],$extra);}
 private function resultFixture(string $type,string $level='no_warning',array $extra=[]):array {return ['scan_type'=>$type,'threat_level'=>$level,'summary'=>'Synthetic transport fixture, not a real verdict.','indicators'=>[],'evidence'=>[['signal'=>'fixture_signal','source'=>'Synthetic fixture','explanation'=>['ar'=>'مؤشر اختباري','en'=>'Synthetic observation']]],'details'=>array_replace(['analysis_status'=>'ok','evidence'=>[],'links_analyzed'=>1,'full_url'=>'https://example.test/PRIVATE_QR_PATH','qr_type'=>'URL','reputation_allowed'=>true],$extra)];}
 private function detect(array $input){return $this->postJson('/scan/auto/detect',$input)->assertOk();}
 private function confirmScan(array $input,string $receipt,array $extra=[]){return $this->postJson('/scan/auto',$input+['auto_receipt'=>$receipt,'confirmed'=>true]+$extra);}
 private function image(string $name='renamed.data'):UploadedFile {return new UploadedFile(base_path('tests/Fixtures/sample-qr.png'),$name,'application/pdf',null,true);}

 public function test_plain_url_bare_domain_long_sms_and_dto_contract():void {
  $u=$this->user();$this->actingAs($u);
  Http::fake(fn($r)=>Http::response(['single_url'=>true,'bare_domain'=>$r['text']==='google.com','filename_like_domain'=>false]));
  foreach(['https://google.com/path'=>'link','google.com'=>'bare_domain'] as $text=>$type){$r=$this->detect(['text'=>$text]);$this->assertSame($type,$r->json('detection.type'));$this->assertArrayNotHasKey('confidence',$r->json('detection'));if($type==='bare_domain')$this->assertContains('domain',$r->json('detection.alternatives'));}
  $text=str_repeat('Urgent pay the parcel fee now. ',30).'https://example.test/PRIVATE_MESSAGE';$r=$this->detect(['text'=>$text]);$this->assertSame('message',$r->json('detection.routed_scanner'));$this->assertStringNotContainsString('PRIVATE_MESSAGE',$r->getContent());
  $dto=new DetectionResult('message','medium',[],['message'],'message');$this->assertSame(['type','confidence','evidence','alternatives','routed_scanner'],array_keys($dto->toArray()));$this->assertSame(0,ScanResult::count());$this->assertSame(100,$u->fresh()->scan_credits);
  $this->postJson('/scan/auto/detect',['text'=>'https://google.com/'.str_repeat('x',2000)])->assertUnprocessable();
 }
 public function test_email_address_never_auto_runs_and_requires_separate_hibp_consent():void {
  $u=$this->user();$this->actingAs($u);$input=['text'=>'synthetic@example.test'];$r=$this->detect($input);$receipt=$r->json('auto_receipt');$this->assertSame('breach',$r->json('detection.routed_scanner'));Http::assertNothingSent();
  $this->confirmScan($input,$receipt,['consent'=>true])->assertUnprocessable();Http::assertNothingSent();
  Http::fake(function($r){$this->assertSame(1,ConsentLog::where('consent_type','provider.hibp.email')->count());return Http::response($this->resultFixture('breach','use_caution',['lookup_status'=>'inconclusive','breach_count'=>null]));});
  $this->confirmScan($input,$receipt,['breach_consent'=>true])->assertOk();Http::assertSentCount(1);$this->assertSame(1,ScanResult::count());$this->assertSame(99,$u->fresh()->scan_credits);
 }
 public function test_renamed_email_and_executable_are_routed_by_content():void {
  $this->actingAs($this->user());
  Http::fake(['*'=>Http::response($this->probe())]);
  $email=UploadedFile::fake()->createWithContent('letter.txt',"From: sender@example.test\r\nReceived: from synthetic\r\nSubject: Fixture\r\n\r\nHarmless");
  $r=$this->detect(['file'=>$email]);$this->assertSame('email',$r->json('detection.routed_scanner'));
  Http::swap(new \Illuminate\Http\Client\Factory);Http::preventStrayRequests();Http::fake(['*'=>Http::response($this->probe(['executable'=>true,'extensions'=>['.exe'],'mime'=>'application/vnd.microsoft.portable-executable','unknown'=>false]))]);
  $pe='MZ'.str_repeat("\0",58).pack('V',64)."PE\0\0".str_repeat("\0",64);$r=$this->detect(['file'=>UploadedFile::fake()->createWithContent('invoice.pdf',$pe)]);
  $this->assertSame('risky_file',$r->json('detection.type'));$this->assertSame('file',$r->json('detection.routed_scanner'));
 }
 public function test_qr_image_with_unrelated_extension_and_declared_mime_remains_qr():void {
  $this->actingAs($this->user());Http::fake(['*'=>Http::response($this->probe(['image'=>true,'mime'=>'image/png','unknown'=>false,'extensions'=>['.png'],'payloads'=>['https://example.test/PRIVATE_QR_PATH'],'ocr_status'=>'ok','qr_status'=>'ok']))]);
  $r=$this->detect(['file'=>$this->image('invoice.txt')]);$this->assertSame('qr',$r->json('detection.routed_scanner'));$this->assertSame('qr_image',$r->json('detection.type'));$this->assertStringNotContainsString('PRIVATE_QR_PATH',$r->getContent());
 }
 public function test_screenshot_qr_plus_text_has_one_verdict_record_and_credit_with_per_part_evidence():void {
  $u=$this->user();$this->actingAs($u);
  Http::fake(function($r){return Http::response(match(basename($r->url())){
   'auto-probe'=>$this->probe(['image'=>true,'mime'=>'image/png','unknown'=>false,'payloads'=>['https://example.test/PRIVATE_QR_PATH'],'text'=>'PRIVATE_OCR_TEXT','ocr_status'=>'ok','qr_status'=>'ok']),
   'qr-payload'=>$this->resultFixture('qr','potential_threat'),
   'message'=>$this->resultFixture('message','use_caution'),default=>[]});});
  $input=['file'=>$this->image()];$r=$this->detect($input);$this->assertSame('combined',$r->json('detection.routed_scanner'));
  $out=$this->confirmScan($input,$r->json('auto_receipt'))->assertOk()->assertJsonCount(2,'parts');$this->assertSame('potential_threat',$out->json('parts.0.view.verdict'));
  Http::assertSent(fn($r)=>str_ends_with($r->url(),'/scan/message')&&$r['qr_urls']===['https://example.test/PRIVATE_QR_PATH']);
  $this->assertSame(1,ScanResult::count());$this->assertSame(99,$u->fresh()->scan_credits);$stored=json_encode(ScanResult::first()->toArray());$this->assertStringNotContainsString('PRIVATE_',$stored);$this->assertSame('mixed_image',ScanResult::first()->details['detected_type']);$this->assertSame(2,ScanResult::first()->details['part_count']);
  $this->assertSame(__('smart.title'),ScanResult::first()->scan_type_label);
 }
 public function test_ambiguous_and_multipart_require_an_explicit_choice():void {
  $u=$this->user();$this->actingAs($u);$text='From: someone@example.test';$r=$this->detect(['text'=>$text]);$this->assertTrue($r->json('requires_choice'));
  $this->confirmScan(['text'=>$text],$r->json('auto_receipt'))->assertUnprocessable();$this->assertSame(100,$u->fresh()->scan_credits);$this->assertSame(0,ScanResult::count());
  Http::fake(['*'=>Http::response($this->probe())]);$r=$this->detect(['text'=>'A harmless message','file'=>UploadedFile::fake()->createWithContent('data.bin',"\0fixture")]);$this->assertSame('multipart',$r->json('detection.type'));$this->assertTrue($r->json('requires_choice'));
 }
 public function test_changed_input_file_name_other_actor_expiry_or_missing_confirmation_cannot_reuse_review():void {
  $u=$this->user();$this->actingAs($u);$r=$this->detect(['text'=>'Harmless private sentence']);$receipt=$r->json('auto_receipt');
  $this->confirmScan(['text'=>'Changed private sentence'],$receipt)->assertUnprocessable();
  $this->postJson('/scan/auto',['text'=>'Harmless private sentence','auto_receipt'=>$receipt])->assertUnprocessable();
  $this->actingAs($this->user('other-auto@example.test'));$this->confirmScan(['text'=>'Harmless private sentence'],$receipt)->assertUnprocessable();
  $this->actingAs($u);$this->travel(11)->minutes();$this->confirmScan(['text'=>'Harmless private sentence'],$receipt)->assertUnprocessable();$this->travelBack();Http::assertNothingSent();
 }
 public function test_empty_oversized_corrupt_unknown_and_archive_limits_are_explicit():void {
  $u=$this->user();$this->actingAs($u);$this->postJson('/scan/auto/detect',[])->assertUnprocessable();$this->postJson('/scan/auto/detect',['text'=>str_repeat('x',10001)])->assertUnprocessable();
  $this->postJson('/scan/auto/detect',['file'=>UploadedFile::fake()->create('oversized.bin',16385)])->assertUnprocessable();
  Http::fake(['*'=>Http::response($this->probe(['structure_mismatch'=>true,'coverage_limited'=>true]))]);$r=$this->detect(['file'=>UploadedFile::fake()->createWithContent('corrupt.png',"\x89PNG\r\n\x1a\nbad")]);$this->assertSame('risky_file',$r->json('detection.type'));$this->assertTrue($r->json('coverage_limited'));
 }
 public function test_registration_override_needs_its_own_permission_and_invalid_override_is_rejected():void {
  $u=$this->user();$this->actingAs($u);Http::fake(['*'=>Http::response(['single_url'=>true,'bare_domain'=>true])]);$r=$this->detect(['text'=>'google.com']);
  $this->confirmScan(['text'=>'google.com'],$r->json('auto_receipt'),['scanner_override'=>'domain'])->assertUnprocessable();
  $this->confirmScan(['text'=>'google.com'],$r->json('auto_receipt'),['scanner_override'=>'breach','breach_consent'=>true])->assertUnprocessable();
  Http::assertSentCount(1);$this->assertSame(100,$u->fresh()->scan_credits);
 }
 public function test_logs_session_and_normal_response_never_keep_content_and_expert_shows_evidence():void {
  $u=$this->user();$this->actingAs($u);$logs=[];Log::listen(function($e)use(&$logs){if($e->message==='Universal detection')$logs[]=$e->context;});
  $r=$this->detect(['text'=>'PRIVATE_RAW_MESSAGE sentence']);$this->assertArrayNotHasKey('evidence',$r->json('detection'));$this->assertStringNotContainsString('PRIVATE_',json_encode($logs));$this->assertStringNotContainsString('PRIVATE_',json_encode(session()->all()));
  $u->forceFill(['experience_level'=>'expert'])->save();$r=$this->detect(['text'=>'PRIVATE_RAW_MESSAGE sentence']);$this->assertSame('medium',$r->json('detection.confidence'));$this->assertNotEmpty($r->json('detection.evidence'));
 }
 public function test_home_workspace_profile_entry_and_rtl_have_unchecked_consents():void {
  $this->get('/')->assertOk()->assertSee('id="home-title"',false)->assertDontSee('data-smart-entry',false)->assertDontSee(__('product.scan_now'))->assertDontSee('.eml');$u=$this->user();$this->actingAs($u)->post('/profile/language',['locale'=>'ar']);
  foreach(['/scan','/profile','/scan/auto'] as $path){$r=$this->get($path)->assertOk()->assertSee('data-smart-entry',false)->assertSee('<html lang="ar" dir="rtl">',false)->assertSee('افحص أي شيء');$this->assertDoesNotMatchRegularExpression('/name="(?:consent|breach_consent|confirmed)"[^>]*checked/',$r->getContent());}
  $this->assertSame(array_keys(require lang_path('ar/smart.php')),array_keys(require lang_path('en/smart.php')));
 }
 public function test_mobile_auto_two_phase_reuses_detector_and_charges_only_confirmation():void {
  $u=$this->user();$token=$u->createToken('mobile-android',['mobile','scan'],now()->addDays(30))->plainTextToken;$this->withToken($token);
  $r=$this->postJson('/api/v1/scan/auto',['text'=>'A harmless synthetic message'])->assertOk()->assertJsonPath('data.status','detected');$receipt=$r->json('data.auto_receipt');$this->assertArrayNotHasKey('confidence',$r->json('data.detection'));$this->assertSame(100,$u->fresh()->scan_credits);
  Http::fake(['*'=>Http::response($this->resultFixture('message'))]);$this->app['auth']->forgetGuards();
  $this->postJson('/api/v1/scan/auto',['phase'=>'run','text'=>'A harmless synthetic message','auto_receipt'=>$receipt,'confirmed'=>true])->assertOk()->assertJsonPath('data.status','scanned')->assertJsonCount(1,'data.parts');
  $this->assertSame(99,$u->fresh()->scan_credits);$this->assertSame(1,ScanResult::count());
 }
 public function test_archive_rejection_unknown_file_and_changed_filename_are_explicit():void {
  $u=$this->user();$this->actingAs($u);Http::fake(['*'=>Http::response($this->probe())]);
  $file=UploadedFile::fake()->createWithContent('data.bin',"\0SYNTHETIC_BINARY");$r=$this->detect(['file'=>$file]);$this->assertSame('file',$r->json('detection.routed_scanner'));
  $changed=UploadedFile::fake()->createWithContent('changed.pdf',"\0SYNTHETIC_BINARY");$this->confirmScan(['file'=>$changed],$r->json('auto_receipt'))->assertUnprocessable();
  Http::swap(new \Illuminate\Http\Client\Factory);Http::preventStrayRequests();Http::fake(['*'=>Http::response($this->probe(['reject_archive'=>true]))]);
  $this->postJson('/scan/auto/detect',['file'=>UploadedFile::fake()->createWithContent('nested.zip','PKsynthetic')])->assertUnprocessable()->assertJsonValidationErrors('input');$this->assertSame(0,ScanResult::count());$this->assertSame(100,$u->fresh()->scan_credits);
 }
 public function test_pasted_full_email_uses_temporary_file_that_is_removed():void {
  $this->actingAs($this->user());$text="From: sender@example.test\nSubject: Synthetic\n\nHarmless full email";$r=$this->detect(['text'=>$text]);$this->assertSame('email',$r->json('detection.routed_scanner'));
  $before=glob(sys_get_temp_dir().DIRECTORY_SEPARATOR.'amanlink-mail-*');Http::fake(['*'=>Http::response($this->resultFixture('email'))]);$this->confirmScan(['text'=>$text],$r->json('auto_receipt'))->assertOk();$after=glob(sys_get_temp_dir().DIRECTORY_SEPARATOR.'amanlink-mail-*');$this->assertSame($before,$after);Http::assertSent(fn($r)=>str_ends_with($r->url(),'/scan/email'));$this->assertSame(1,ScanResult::count());
 }
 public function test_all_failed_parts_refund_and_detection_rate_limit_never_debits_credits():void {
  $u=$this->user();$this->actingAs($u);$r=$this->detect(['text'=>'A harmless sentence']);Http::fake(['*'=>Http::response(['error'=>'PRIVATE_ENGINE_FAILURE'],503)]);
  $this->confirmScan(['text'=>'A harmless sentence'],$r->json('auto_receipt'))->assertStatus(503)->assertDontSee('PRIVATE_ENGINE_FAILURE');$this->assertSame(100,$u->fresh()->scan_credits);$this->assertSame(0,ScanResult::count());
  for($i=0;$i<4;$i++)$this->detect(['text'=>'A harmless sentence']);$this->postJson('/scan/auto/detect',['text'=>'A harmless sentence'])->assertStatus(429);$this->assertSame(100,$u->fresh()->scan_credits);
 }
 public function test_no_javascript_review_works_and_invalid_json_file_or_stale_policy_cannot_run():void {
  $u=$this->user();$this->actingAs($u);$text='A harmless synthetic message';
  $r=$this->post('/scan/auto/detect',['text'=>$text])->assertOk()->assertViewIs('smart.review')->assertSee('name="confirmed"',false);
  $receipt=$r->viewData('auto_receipt');Http::fake(['*'=>Http::response($this->resultFixture('message'))]);
  $this->post('/scan/auto',['text'=>$text,'auto_receipt'=>$receipt,'confirmed'=>1])->assertOk()->assertViewIs('smart.result')->assertSee(__('smart.parts'))->assertSee('data-fraud-advice',false);
  $this->postJson('/scan/auto/detect',['file'=>'PRIVATE_BASE64_INPUT'])->assertUnprocessable()->assertDontSee('PRIVATE_BASE64_INPUT');
  config(['legal.version'=>'changed-policy']);$this->confirmScan(['text'=>$text],$receipt)->assertUnprocessable();$this->assertSame(1,ScanResult::count());
 }
 public function test_mixed_file_threat_preserves_file_advice_and_bank_banner_from_message():void {
  $u=$this->user();$this->actingAs($u);
  Http::fake(function($r){$type=basename($r->url());if($type==='auto-probe')return Http::response($this->probe());$result=$this->resultFixture($type,$type==='file'?'potential_threat':'use_caution');if($type==='message')$result['evidence'][0]['signal']='bank_claim';return Http::response($result);});
  $input=['text'=>'Synthetic bank request sentence','file'=>UploadedFile::fake()->createWithContent('sample.bin',"\0harmless")];$d=$this->detect($input);
  $r=$this->confirmScan($input,$d->json('auto_receipt'),['scanner_override'=>'combined'])->assertOk();$this->assertSame(__('fraud.steps.file'),$r->json('presentation.fraud_advice.steps.0'));$this->assertTrue($r->json('presentation.fraud_advice.show_banner'));$this->assertSame(1,ScanResult::count());
 }
}
