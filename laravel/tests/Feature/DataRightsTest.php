<?php
namespace Tests\Feature;
use App\Models\{ConsentLog,ScanCase,ScanResult,User};
use App\Services\Web\{ConsentLedger,DataReauthentication,LegalDesk};
use App\Services\Scan\LinkScan;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\{DB,Http};
use Laravel\Socialite\Facades\Socialite;
use Laravel\Socialite\Two\{GoogleProvider,User as SocialUser,InvalidStateException};
use Tests\TestCase;
final class DataRightsTest extends TestCase {
 protected function setUp():void {parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();config(['services.google.client_id'=>'synthetic-client','services.google.client_secret'=>'synthetic-secret','services.google.redirect'=>'http://localhost/auth/google/callback']);}
 private function member(string $email='rights@example.test'):User {$u=User::create(['name'=>'Rights fixture','email'=>$email,'provider'=>'google','provider_id'=>'subject-'.$email]);$u->forceFill(['email_verified_at'=>now()])->save();return $u;}
 private function provider(User $u,?string $id=null,bool $verified=true):void {
  $social=(new SocialUser)->map(['id'=>$id??$u->provider_id,'email'=>$u->email,'name'=>$u->name,'avatar'=>null]);$social->user=['email_verified'=>$verified];
  $provider=$this->createMock(GoogleProvider::class);$provider->method('user')->willReturn($social);
  Socialite::swap(new class($provider){public function __construct(private $p){}public function driver($name){return $this->p;}});
 }
 private function begin(User $u):string {
  $this->actingAs($u)->post('/account/reauthenticate')->assertRedirect('/auth/google');
  $r=$this->get('/auth/google')->assertRedirect();parse_str(parse_url($r->headers->get('Location'),PHP_URL_QUERY),$q);
  $this->assertSame('select_account',$q['prompt']);$this->assertSame($q['state'],session('state'));return $q['state'];
 }
 public function test_all_data_download_routes_require_authentication_and_fresh_same_user_verification():void {
  $this->get('/account/data/download?format=json')->assertRedirect('/');
  $u=$this->member();$this->actingAs($u);
  foreach(['/account/data/download?format=json','/profile/history.csv','/safety/export','/cases/1/download'] as $path)$this->get($path)->assertRedirect('/account/data');
  foreach([['user_id'=>$u->id,'at'=>now()->subMinutes(5)->timestamp],['user_id'=>$u->id+1,'at'=>now()->timestamp],['user_id'=>$u->id,'at'=>now()->addSecond()->timestamp]] as $grant){
   $this->withSession(['data_rights.confirmed'=>$grant])->get('/account/data/download?format=json')->assertRedirect('/account/data');
  }
 }
 public function test_state_bound_same_account_oauth_exchange_grants_only_five_minutes():void {
  $u=$this->member();$state=$this->begin($u);$this->provider($u);
  $this->get('/auth/google/callback?code=synthetic&state='.urlencode($state))->assertRedirect('/account/data')->assertSessionHas('data_rights.confirmed.user_id',$u->id)->assertSessionMissing('data_rights.intent');
  $this->get('/account/data/download?format=json')->assertOk();
  $this->travel(5)->minutes();$this->get('/account/data/download?format=json')->assertRedirect('/account/data');
 }
 public function test_wrong_provider_identity_never_switches_accounts_or_unlocks_export():void {
  $u=$this->member();$state=$this->begin($u);$this->provider($u,'wrong-subject');
  $this->get('/auth/google/callback?code=synthetic&state='.$state)->assertRedirect('/account/data')->assertSessionMissing('data_rights.confirmed');
  $this->assertAuthenticatedAs($u);$this->assertSame(1,User::count());
 }
 public function test_invalid_oauth_state_is_rejected_before_network_or_confirmation():void {
  $u=$this->member();$this->begin($u);
  $this->get('/auth/google/callback?code=synthetic&state=wrong')->assertRedirect('/account/data')->assertSessionMissing('data_rights.confirmed');Http::assertNothingSent();
 }
 public function test_expired_and_unverified_reauthentication_stay_locked():void {
  $u=$this->member();$state=$this->begin($u);$this->provider($u);$this->travel(5)->minutes();
  $this->get('/auth/google/callback?code=synthetic&state='.$state)->assertRedirect('/account/data')->assertSessionMissing('data_rights.confirmed');
 }
 public function test_unverified_google_response_does_not_confirm_export():void {
  $u=$this->member();$state=$this->begin($u);$this->provider($u,verified:false);
  $this->get('/auth/google/callback?code=synthetic&state='.$state)->assertRedirect('/account/data')->assertSessionMissing('data_rights.confirmed');
 }
 public function test_ordinary_login_and_cancelled_reauthentication_do_not_unlock_exports():void {
  $u=$this->member();$this->actingAs($u)->post('/account/reauthenticate');
  $this->get('/auth/google/callback?error=access_denied')->assertRedirect('/account/data')->assertSessionMissing('data_rights');
  $this->provider($u);$this->get('/auth/google/callback?code=synthetic')->assertRedirect('/scan')->assertSessionMissing('data_rights.confirmed');
 }
 public function test_json_csv_are_owned_fixed_schema_and_exclude_secrets_raw_inputs_and_other_accounts():void {
  $u=$this->member();$other=$this->member('other-private@example.test');
  $u->forceFill(['name'=>'=HYPERLINK("test")','remember_token'=>'REMEMBER_SECRET','avatar'=>'https://lh3.googleusercontent.com/a/photo?token=PHOTO_SECRET'])->save();
  foreach([$u,$other] as $owner){ScanResult::create(['user_id'=>$owner->id,'scan_type'=>'sms','threat_level'=>'no_warning','summary'=>'RAW_MESSAGE_SECRET','details'=>['secret'=>'PROVIDER_SECRET','email'=>'RAW_EMAIL_SECRET','full_url'=>'QR_URL_SECRET']]);
   ScanCase::create(['user_id'=>$owner->id,'capture_id'=>(string)\Illuminate\Support\Str::uuid(),'title'=>'CASE_TITLE_SECRET','scan_type'=>'sms','threat_level'=>'no_warning','snapshot'=>['api_key'=>'CASE_KEY_SECRET','message'=>'CASE_RAW_SECRET'],'snapshot_sha256'=>str_repeat('a',64)]);
  }
  app(LegalDesk::class)->accept($u);app(LegalDesk::class)->submit($u,'rights','copy','ar');
  $this->actingAs($u);$this->verifiedExportSession($u);
  $response=$this->get('/account/data/download?format=json')->assertOk()->assertHeader('Cache-Control','no-store, private')->assertHeader('X-Content-Type-Options','nosniff');
  $raw=$response->streamedContent();$data=json_decode($raw,true,512,JSON_THROW_ON_ERROR);
  foreach(['history','cases','consents','privacy_requests'] as $section)$this->assertCount(1,$data[$section]);
  $this->assertSame($u->email,$data['profile'][0]['email']);$this->assertSame('Asia/Amman',$data['timezone']);
  $csv=$this->get('/account/data/download?format=csv')->assertOk()->streamedContent();$this->assertStringContainsString("'=HYPERLINK",$csv);
  foreach(['REMEMBER_SECRET','PHOTO_SECRET','RAW_MESSAGE_SECRET','PROVIDER_SECRET','RAW_EMAIL_SECRET','QR_URL_SECRET','CASE_TITLE_SECRET','CASE_KEY_SECRET','CASE_RAW_SECRET',$other->email,$u->provider_id] as $secret){$this->assertStringNotContainsString($secret,$raw);$this->assertStringNotContainsString($secret,$csv);}
 }
 public function test_full_export_is_not_truncated_at_old_ten_thousand_limit():void {
  $u=$this->member();$rows=[];for($i=0;$i<10001;$i++)$rows[]=['user_id'=>$u->id,'scan_type'=>'link','threat_level'=>'no_warning','summary'=>'Synthetic fixture','created_at'=>now(),'updated_at'=>now()];
  foreach(array_chunk($rows,200) as $batch)DB::table('scan_results')->insert($batch);
  $this->actingAs($u);$this->verifiedExportSession($u);$data=json_decode($this->get('/account/data/download?format=json')->assertOk()->streamedContent(),true);
  $this->assertCount(10001,$data['history']);
 }
 public function test_policy_receipts_are_atomic_append_only_and_include_withdrawal():void {
  $u=$this->member();$desk=app(LegalDesk::class);$desk->accept($u);$desk->withdraw($u);
  $this->assertSame([true,false],ConsentLog::orderBy('id')->pluck('granted')->all());
  $this->assertSame([config('legal.version')],ConsentLog::pluck('policy_version')->unique()->all());
  $this->expectException(\LogicException::class);ConsentLog::first()->update(['granted'=>false]);
 }
 public function test_provider_permissions_recorded_before_dispatch_without_content_and_absent_without_consent():void {
  $u=$this->member();$seen=0;
  Http::fake(function()use(&$seen){$seen=ConsentLog::count();return Http::response(['scan_type'=>'link','threat_level'=>'no_warning','summary'=>'Synthetic fixture','indicators'=>[],'details'=>[]]);});
  app(LinkScan::class)->scan('https://example.test/PRIVATE_URL',false,$u);$this->assertSame(0,ConsentLog::count());
  app(LinkScan::class)->scan('https://example.test/PRIVATE_URL',true,$u);$this->assertSame(2,$seen);
  $this->assertSame(['provider.safe_browsing.link','provider.virustotal.link'],ConsentLog::orderBy('id')->pluck('consent_type')->all());
  $this->assertStringNotContainsString('PRIVATE_URL',json_encode(DB::table('consent_logs')->get()));
  foreach(['file'=>1,'sms'=>1,'message'=>1,'qr'=>2,'breach'=>1,'email'=>1] as $type=>$count){$before=ConsentLog::count();app(ConsentLedger::class)->providers($u,$type,true);$this->assertSame($before+$count,ConsentLog::count());}
 }
 public function test_receipt_failure_prevents_provider_dispatch_and_rolls_back_policy_update():void {
  $u=$this->member();
  DB::listen(function($query){if(str_contains(strtolower($query->sql),'insert into') && str_contains($query->sql,'consent_logs'))throw new \RuntimeException('Synthetic receipt failure');});
  try{app(LinkScan::class)->scan('https://example.test',true,$u);$this->fail('Dispatch must fail closed.');}catch(\RuntimeException $e){$this->assertSame('Synthetic receipt failure',$e->getMessage());}
  Http::assertNothingSent();$this->assertSame(0,ConsentLog::count());
  try{app(LegalDesk::class)->accept($u);$this->fail('Policy update must roll back.');}catch(\RuntimeException $e){$this->assertSame('Synthetic receipt failure',$e->getMessage());}
  $this->assertNull($u->fresh()->legal_accepted_at);$this->assertSame(0,ConsentLog::count());
 }
 public function test_withdrawal_receipt_identifies_the_policy_actually_accepted():void {
  $u=$this->member();$old=config('legal.version');app(LegalDesk::class)->accept($u);config(['legal.version'=>'future-policy']);app(LegalDesk::class)->withdraw($u);
  $this->assertSame($old,ConsentLog::orderByDesc('id')->first()->policy_version);
 }
 public function test_password_range_receipt_requires_explicit_consent_and_never_retains_password_or_hash():void {
  $this->postJson('/account/consents/password-range',['consent'=>true])->assertUnauthorized();
  $this->actingAs($this->member())->postJson('/account/consents/password-range',[])->assertUnprocessable();
  $this->postJson('/account/consents/password-range',['consent'=>true,'password'=>'PRIVATE_PASSWORD','hash'=>'PRIVATE_HASH','prefix'=>'PRIVATE_PREFIX','result'=>'PRIVATE_RESULT'])->assertOk()->assertJson(['recorded'=>true]);
  $row=ConsentLog::firstOrFail();$this->assertSame('provider.hibp.password_range',$row->consent_type);
  $raw=json_encode(DB::table('consent_logs')->get());foreach(['PRIVATE_PASSWORD','PRIVATE_HASH','PRIVATE_PREFIX','PRIVATE_RESULT'] as $private)$this->assertStringNotContainsString($private,$raw);
  Http::assertNothingSent();
 }
 public function test_deletion_confirmation_leaves_active_account_until_confirmed_and_preserves_window():void {
  $u=$this->member();$this->actingAs($u)->get('/account/data?lang=ar')->assertOk()->assertSee('dir="rtl"',false)->assertSee('name="phrase"',false)->assertSee('14');
  $this->delete('/safety/account',['confirm'=>1,'phrase'=>'PRIVATE_INVALID'])->assertSessionHasErrors('phrase')->assertSessionMissing('_old_input.phrase');$this->assertNull($u->fresh()->deleted_at);
  $this->delete('/safety/account',['confirm'=>1,'phrase'=>'DELETE'])->assertRedirect('/');$deleted=User::withTrashed()->findOrFail($u->id);$this->assertTrue($deleted->trashed());$this->assertNotNull($deleted->deletion_requested_at);
 }
 public function test_consent_receipts_survive_restore_window_and_cascade_only_on_final_account_purge():void {
  $u=$this->member();app(LegalDesk::class)->accept($u);$u->forceFill(['deletion_requested_at'=>now()])->save();$u->delete();
  $this->assertSame(1,ConsentLog::count());$u->restore();$this->assertSame(1,ConsentLog::count());$u->forceDelete();$this->assertSame(0,ConsentLog::count());
 }
 public function test_export_ui_and_csv_headers_are_bilingual_and_invalid_format_is_not_flashed():void {
  $u=$this->member();$this->actingAs($u)->get('/account/data?lang=en')->assertOk()->assertSee('dir="ltr"',false)->assertSee(__('rights.title'));
  $this->verifiedExportSession($u);$this->get('/account/data/download?format=csv')->assertOk();
  $this->assertStringContainsString('Section,',$this->get('/account/data/download?format=csv')->streamedContent());
  $this->get('/account/data?lang=ar')->assertOk()->assertSee('dir="rtl"',false);$csv=$this->get('/account/data/download?format=csv')->assertOk()->streamedContent();$this->assertStringContainsString('القسم',$csv);
  $this->get('/account/data/download?format=PRIVATE_INVALID')->assertSessionHasErrors('format')->assertSessionMissing('_old_input.format');
 }
}
