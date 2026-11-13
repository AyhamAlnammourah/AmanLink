<?php
namespace Tests\Feature;

use App\Models\{User,ScanResult,ConsentLog,MobileDevice,MobileReport};
use App\Services\Mobile\{GoogleIdToken,ApiProblem,MobileScanResult};
use App\Services\{PublicDestination};
use Firebase\JWT\JWT;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\{Cache,DB,Http};
use Laravel\Sanctum\PersonalAccessToken;
use Tests\TestCase;

final class MobileApiV1Test extends TestCase {
    private static ?string $privateKey=null;
    private static array $jwks=[];
    protected function setUp():void {
        parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();Cache::flush();
        config(['mobile.google.android.audience'=>'android-server-fixture','mobile.google.ios.audience'=>'ios-server-fixture']);
        if(self::$privateKey===null){$options=['config'=>base_path('tests/Fixtures/openssl-test.cnf'),'private_key_bits'=>2048,'private_key_type'=>OPENSSL_KEYTYPE_RSA];$key=openssl_pkey_new($options);openssl_pkey_export($key,self::$privateKey,null,$options);$d=openssl_pkey_get_details($key)['rsa'];self::$jwks=['keys'=>[['kid'=>'fixture-key','kty'=>'RSA','alg'=>'RS256','use'=>'sig','n'=>JWT::urlsafeB64Encode($d['n']),'e'=>JWT::urlsafeB64Encode($d['e'])]]];}
        Cache::put('mobile.google.public-jwks',self::$jwks,300);
    }
    private function user(string $email='mobile@example.test',string $subject='12345'):User {$u=User::create(['name'=>'Synthetic mobile user','email'=>$email,'provider'=>'google','provider_id'=>$subject]);$u->forceFill(['email_verified_at'=>now(),'scan_credits'=>100,'daily_scan_limit'=>100])->save();return $u;}
    private function jwt(array $overrides=[]):string {return JWT::encode(array_replace(['iss'=>'https://accounts.google.com','aud'=>'android-server-fixture','sub'=>'12345','email'=>'mobile@example.test','email_verified'=>true,'iat'=>time()-5,'exp'=>time()+3600,'name'=>'Synthetic signed profile','picture'=>'https://lh3.googleusercontent.com/fixture'], $overrides),self::$privateKey,'RS256','fixture-key');}
    private function token(User $u,array $abilities=['mobile','profile','scan','history','devices','reports','logout'],string $platform='android'):string {return $u->createToken('mobile-'.$platform,$abilities,now()->addDays(30))->plainTextToken;}
    private function api(string $method,string $path,array $data=[],?string $token=null){
        $this->app['auth']->forgetGuards();$this->withHeader('Authorization',$token?'Bearer '.$token:'');
        if(array_filter($data,fn($v)=>$v instanceof UploadedFile))return $this->post('/api/v1'.$path,$data,['Accept'=>'application/json','Content-Type'=>'multipart/form-data']);
        return $this->json($method,'/api/v1'.$path,$data);
    }
    private function scanFixture(string $type):array {return ['scan_type'=>$type,'threat_level'=>'use_caution','summary'=>'Synthetic transport fixture only','summary_ar'=>'عينة اختبار نقل فقط','indicators'=>[],
        'details'=>['analysis_status'=>'ok','lookup_status'=>'ok','host'=>'example.test','raw_message'=>'PRIVATE_RAW','headers'=>['secret'=>'PRIVATE_HEADER'],'full_url'=>'https://example.test/TRANSIENT_QR','qr_type'=>'URL','total_codes_found'=>1,'breach_count'=>1,'breaches'=>[['name'=>'SyntheticIncident','date'=>'2024-01-01','data_classes'=>['Email addresses']]]],
        'evidence'=>[['signal'=>'synthetic_signal','source'=>'Synthetic test fixture','weight'=>99,'explanation'=>['ar'=>'سبب تجريبي','en'=>'Synthetic explanation']]],'analysis'=>['rules_sha256'=>str_repeat('a',64),'secret'=>'PRIVATE_KEY']];}

    public function test_signed_google_exchange_links_by_subject_and_returns_only_hashed_expiring_mobile_token():void {
        $u=$this->user();$idToken=$this->jwt(['picture'=>'https://lh3.googleusercontent.com/fixture?token=PRIVATE_PHOTO_TOKEN']);$r=$this->api('POST','/auth/google',['id_token'=>$idToken,'platform'=>'android'])->assertOk();
        $access=$r->json('data.access_token');$this->assertIsString($access);$this->assertSame($u->id,$r->json('data.user.id'));$this->assertSame(1,User::count());
        $pat=PersonalAccessToken::firstOrFail();$this->assertSame(hash('sha256',explode('|',$access,2)[1]),$pat->token);$this->assertLessThanOrEqual(now()->addDays(30)->timestamp,$pat->expires_at->timestamp);$this->assertNotContains('*',$pat->abilities);$this->assertNotContains('admin',$pat->abilities);
        $this->assertStringNotContainsString($idToken,json_encode(DB::table('personal_access_tokens')->first()));
        $this->api('GET','/me',token:$access)->assertOk()->assertJsonPath('data.timezone','Asia/Amman')->assertJsonPath('data.view_mode','normal')->assertJsonPath('data.credits',100)->assertDontSee('PRIVATE_PHOTO_TOKEN')->assertJsonPath('data.avatar_url','https://lh3.googleusercontent.com/fixture');
        Http::assertNothingSent();
    }
    public function test_platform_audience_issuer_signature_expiry_email_and_presenter_are_verified():void {
        $verifier=app(GoogleIdToken::class);
        foreach([['aud'=>'foreign-client'],['iss'=>'https://attacker.test'],['exp'=>time()-1],['email_verified'=>false],['azp'=>'foreign-presenter'],['iat'=>time()+600],['sub'=>''],['email'=>'invalid']] as $override){try{$verifier->verify($this->jwt($override),'android');$this->fail('Invalid signed claims accepted');}catch(ApiProblem $e){$this->assertSame('invalid_identity',$e->errorCode);}}
        $signed=$this->jwt();$parts=explode('.',$signed);$parts[1]=JWT::urlsafeB64Encode(json_encode(['sub'=>'999','exp'=>time()+3600]));
        try{$verifier->verify(implode('.',$parts),'android');$this->fail('Invalid signature accepted');}catch(ApiProblem $e){$this->assertSame('invalid_identity',$e->errorCode);}
        $this->api('POST','/auth/google',['id_token'=>$signed,'platform'=>'ios'])->assertStatus(401);
        $this->api('POST','/auth/google',['id_token'=>$this->jwt(['aud'=>'ios-server-fixture']),'platform'=>'ios'])->assertOk();
        config(['mobile.google.android.presenter'=>'native-android-fixture']);$this->assertSame('12345',$verifier->verify($this->jwt(['azp'=>'native-android-fixture']),'android')['sub']);
        Http::assertNothingSent();
    }
    public function test_public_key_fetch_is_fixed_origin_pinned_cached_and_failure_is_closed():void {
        Cache::forget('mobile.google.public-jwks');$guard=$this->createMock(PublicDestination::class);$guard->expects($this->once())->method('options')->with('https://www.googleapis.com/oauth2/v3/certs')->willReturn(['verify'=>true,'allow_redirects'=>false,'proxy'=>'']);$this->app->instance(PublicDestination::class,$guard);
        Http::fake(['https://www.googleapis.com/oauth2/v3/certs'=>Http::response(self::$jwks,200,['Cache-Control'=>'public, max-age=600'])]);
        $this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertOk();
        $this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertOk();Http::assertSentCount(1);
        Http::assertSent(fn($r)=>!str_contains($r->body(),'mobile@example.test')&&!str_contains($r->url(),'token='));
    }
    public function test_unconfigured_or_unavailable_identity_never_creates_a_user_or_token():void {
        config(['mobile.google.android.audience'=>null]);$this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertStatus(503)->assertJsonPath('error.code','auth_unavailable');
        $this->assertSame(0,User::count());$this->assertSame(0,PersonalAccessToken::count());Http::assertNothingSent();
    }
    public function test_unavailable_google_keys_and_algorithm_confusion_never_issue_tokens():void {
        $bad=JWT::encode(['sub'=>'12345','exp'=>time()+3600],str_repeat('synthetic-test-only-',3),'HS256','fixture-key');
        $this->api('POST','/auth/google',['id_token'=>$bad,'platform'=>'android'])->assertUnauthorized()->assertJsonPath('error.code','invalid_identity');Http::assertNothingSent();
        Cache::forget('mobile.google.public-jwks');$guard=$this->createMock(PublicDestination::class);$guard->method('options')->willReturn(['verify'=>true,'allow_redirects'=>false,'proxy'=>'']);$this->app->instance(PublicDestination::class,$guard);
        Http::fake(['*'=>Http::response(['error'=>'PRIVATE_GOOGLE_ERROR'],503)]);
        $this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertStatus(503)->assertDontSee('PRIVATE_GOOGLE_ERROR');
        $this->assertSame(0,User::count());$this->assertSame(0,PersonalAccessToken::count());
    }
    public function test_email_collision_suspension_and_pending_deletion_do_not_link_or_restore():void {
        $u=$this->user(subject:'different-subject');$this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertStatus(409);
        $u->forceFill(['provider_id'=>'12345','is_suspended'=>true])->save();$this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertStatus(403);
        $u->forceFill(['is_suspended'=>false,'deletion_requested_at'=>now()])->save();$u->delete();$this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertStatus(403);
        $this->assertTrue($u->fresh()->trashed());$this->assertSame(0,PersonalAccessToken::count());
    }
    public function test_bearer_only_expiry_ability_and_revocation_boundaries():void {
        $u=$this->user();$this->actingAs($u,'web')->getJson('/api/v1/me')->assertUnauthorized();
        $narrow=$this->token($u,['mobile','history']);$this->api('GET','/me',token:$narrow)->assertForbidden();
        $access=$this->token($u);$this->api('GET','/me',token:$access)->assertOk();
        $this->app['auth']->forgetGuards();$this->withHeader('Authorization','Bearer '.$access)->post('/api/v1/auth/logout',[])->assertOk();$this->api('GET','/me',token:$access)->assertUnauthorized();
        $expired=$u->createToken('mobile-android',['mobile','profile'],now()->subSecond())->plainTextToken;$this->api('GET','/me',token:$expired)->assertUnauthorized();
        $this->api('GET','/does-not-exist')->assertNotFound()->assertJsonStructure(['error'=>['code','message'=>['ar','en']],'meta'=>['api_version','request_id']]);
    }
    public function test_all_seven_scans_reuse_services_consent_quota_and_normal_only_projection():void {
        $u=$this->user();$access=$this->token($u);Http::fake(fn($r)=>Http::response($this->scanFixture(basename($r->url()))));
        $cases=['link'=>['url'=>'https://example.test/PRIVATE_INPUT'],'sms'=>['message'=>'PRIVATE_INPUT'],
            'file'=>['file'=>UploadedFile::fake()->createWithContent('harmless.txt','Harmless synthetic fixture')],
            'qr'=>['image'=>new UploadedFile(base_path('tests/Fixtures/sample-qr.png'),'qr.png','image/png',null,true)],
            'domain'=>['domain'=>'example.test','lookup_consent'=>true],
            'email'=>['file'=>UploadedFile::fake()->createWithContent('sample.eml',"From: sender@example.test\r\nSubject: Synthetic\r\n\r\nHarmless")],
            'breach'=>['email'=>'fixture@example.test','consent'=>true]];
        foreach($cases as $type=>$input){
            $r=$this->api('POST','/scan/'.$type,$input,$access)->assertOk()->assertJsonPath('data.scanner',$type)->assertJsonStructure(['data'=>['summary'=>['ar','en'],'recommended_action'=>['ar','en'],'evidence']]);
            $this->assertStringNotContainsString('PRIVATE_',$r->getContent());$this->assertArrayNotHasKey('details',$r->json('data'));$this->assertArrayNotHasKey('analysis',$r->json('data'));$this->assertArrayNotHasKey('weight',$r->json('data.evidence.0'));
            if($type==='qr')$r->assertJsonPath('data.qr_urls.0','https://example.test/TRANSIENT_QR');
            if($type==='domain')$r->assertJsonPath('data.verdict',null)->assertJsonPath('data.verdict_available',false);
        }
        Http::assertSentCount(7);Http::assertSent(fn($r)=>str_ends_with($r->url(),'/scan/sms')&&$r['user_consent']===false);
        $this->assertSame(93,$u->fresh()->scan_credits);$this->assertSame(7,ScanResult::count());$this->assertSame(7,DB::table('scan_usages')->where('status','completed')->count());
        $stored=json_encode(ScanResult::all()->toArray());$this->assertStringNotContainsString('PRIVATE_',$stored);$this->assertStringNotContainsString('TRANSIENT_QR',$stored);
        $this->assertSame(1,ConsentLog::where('consent_type','provider.hibp.email')->count());$this->assertSame(1,ConsentLog::where('consent_type','lookup.registration.domain')->count());
    }
    public function test_invalid_uploads_missing_consent_quota_and_engine_failure_refund_correctly():void {
        $u=$this->user();$access=$this->token($u);$credits=$u->scan_credits;
        $this->api('POST','/scan/breach',['email'=>'PRIVATE_INVALID'],$access)->assertUnprocessable()->assertDontSee('PRIVATE_INVALID');
        $this->api('POST','/scan/domain',['domain'=>'example.test'],$access)->assertUnprocessable();
        $this->api('POST','/scan/qr',['image'=>UploadedFile::fake()->createWithContent('bad.png','not an image')],$access)->assertUnprocessable();
        $this->api('POST','/scan/file',['file'=>UploadedFile::fake()->create('large.bin',16385)],$access)->assertUnprocessable();
        Http::assertNothingSent();$this->assertSame($credits,$u->fresh()->scan_credits);
        Http::fake(['*'=>Http::response(['error'=>'PRIVATE_ENGINE_SECRET'],503)]);
        $this->api('POST','/scan/link',['url'=>'https://example.test'],$access)->assertStatus(503)->assertDontSee('PRIVATE_ENGINE_SECRET');$this->assertSame($credits,$u->fresh()->scan_credits);
        $u->forceFill(['scan_credits'=>0])->save();$this->api('POST','/scan/link',['url'=>'https://example.test'],$access)->assertStatus(429)->assertJsonPath('error.code','quota_exceeded');
    }
    public function test_unavailable_projection_has_no_safe_verdict_and_keeps_real_evidence():void {
        $r=$this->scanFixture('sms');$r['details']['analysis_status']='inconclusive';
        $out=app(MobileScanResult::class)->make($r);$this->assertNull($out['verdict']);$this->assertFalse($out['verdict_available']);$this->assertSame('inconclusive',$out['availability']);$this->assertCount(1,$out['evidence']);
    }
    public function test_nested_optional_provider_failures_and_unreported_link_coverage_are_not_success():void {
        $project=app(MobileScanResult::class);
        $sms=$this->scanFixture('sms');$sms['details']['gemini']=['status'=>'inconclusive'];$this->assertSame('inconclusive',$project->make($sms)['availability']);
        $qr=$this->scanFixture('qr');$qr['details']['reputation_checks']=[['status'=>'unavailable']];$this->assertNull($project->make($qr)['verdict']);
        $link=$this->scanFixture('link');$link['details']['external_apis_used']=['safe_browsing','virustotal'];$out=$project->make($link);$this->assertNull($out['verdict']);$this->assertSame('inconclusive',$out['availability']);
        $link['threat_level']='potential_threat';$out=$project->make($link);$this->assertSame('partial',$out['availability']);$this->assertSame('potential_threat',$out['verdict']);
    }
    public function test_history_and_reports_are_owned_categorical_metadata_only():void {
        $u=$this->user();$other=$this->user('other@example.test','67890');$access=$this->token($u);
        $own=ScanResult::create(['user_id'=>$u->id,'scan_type'=>'sms','threat_level'=>'use_caution','summary'=>'PRIVATE_LEGACY_SUMMARY','details'=>['raw'=>'PRIVATE_LEGACY_DATA']]);
        $foreign=ScanResult::create(['user_id'=>$other->id,'scan_type'=>'sms','threat_level'=>'use_caution','summary'=>'Other','details'=>[]]);
        $this->api('GET','/history',token:$access)->assertOk()->assertJsonPath('data.total',1)->assertDontSee('PRIVATE_');
        $this->api('POST','/reports',['scan_id'=>$foreign->id,'category'=>'scam','consent'=>true],$access)->assertNotFound();
        $this->api('POST','/reports',['scan_id'=>$own->id,'category'=>'incorrect_verdict','expected_verdict'=>'no_warning','consent'=>true,'text'=>'PRIVATE_UNKNOWN','url'=>'https://private.test'],$access)->assertCreated()->assertJsonPath('data.status','pending');
        $this->api('GET','/reports',token:$access)->assertOk()->assertJsonPath('data.total',1)->assertDontSee('PRIVATE_');$this->assertStringNotContainsString('PRIVATE_',json_encode(MobileReport::all()->toArray()));
    }
    public function test_push_registration_requires_consent_is_encrypted_owned_and_revoked_with_token():void {
        $u=$this->user();$access=$this->token($u);$push='SYNTHETIC_PUSH_TOKEN_PRIVATE_123456789';
        $v=['platform'=>'android','provider'=>'fcm','push_token'=>$push];
        $this->api('POST','/devices',$v,$access)->assertUnprocessable();
        $r=$this->api('POST','/devices',$v+['consent'=>true],$access)->assertCreated()->assertDontSee($push);$id=$r->json('data.id');
        $this->assertNotSame($push,DB::table('mobile_devices')->value('push_token'));$this->assertSame($push,MobileDevice::first()->push_token);
        $this->api('GET','/devices',token:$access)->assertOk()->assertDontSee($push)->assertDontSee('token_hash');
        $other=$this->user('other@example.test','99999');$foreign=$this->token($other);$this->api('DELETE','/devices/'.$id,token:$foreign)->assertNotFound();
        $this->api('POST','/devices',$v+['consent'=>true],$foreign)->assertStatus(409);
        $this->api('DELETE','/devices/'.$id,token:$access)->assertOk();$this->assertSame(1,ConsentLog::where('consent_type','mobile.push')->where('granted',false)->count());
        $this->api('POST','/devices',$v+['consent'=>true],$access)->assertCreated();$this->api('POST','/auth/logout',token:$access)->assertOk();$this->assertSame(0,MobileDevice::count());
    }
    public function test_account_deletion_revokes_tokens_and_exports_exclude_all_token_secrets():void {
        $u=$this->user();$access=$this->token($u);$push='SYNTHETIC_PUSH_PRIVATE_123456789';
        $this->api('POST','/devices',['platform'=>'android','provider'=>'fcm','push_token'=>$push,'consent'=>true],$access)->assertCreated();
        // Inspect the streaming callback without writing an export file.
        ob_start();app(\App\Services\Web\AccountDataExport::class)->download($u,'json')->sendContent();$text=ob_get_clean();
        $this->assertStringNotContainsString($access,$text);$this->assertStringNotContainsString($push,$text);$this->assertStringNotContainsString('token_hash',$text);$this->assertStringContainsString('mobile_devices',$text);
        $u->delete();$this->assertSame(0,PersonalAccessToken::count());$this->assertSame(0,MobileDevice::count());$this->api('GET','/me',token:$access)->assertUnauthorized();
    }
    public function test_token_rate_limits_do_not_reset_with_another_token_on_same_account():void {
        $u=$this->user();$first=$this->token($u);$second=$this->token($u);
        for($i=0;$i<60;$i++)$this->api('GET','/me',token:$first)->assertOk();
        $this->api('GET','/me',token:$first)->assertStatus(429)->assertHeader('Retry-After');
        $this->api('GET','/me',token:$second)->assertOk();
        $this->assertSame(2,PersonalAccessToken::count());
    }
    public function test_token_limit_and_owned_revocation_never_expose_hashes():void {
        $u=$this->user();$first=$this->token($u);for($i=0;$i<9;$i++)$this->token($u);
        $this->api('POST','/auth/google',['id_token'=>$this->jwt(),'platform'=>'android'])->assertStatus(429)->assertJsonPath('error.code','token_limit');
        $other=$this->user('foreign-token@example.test','77777');$this->token($other);$foreign=$other->tokens()->first()->id;
        $this->api('DELETE','/tokens/'.$foreign,token:$first)->assertNotFound();
        $this->api('GET','/tokens',token:$first)->assertOk()->assertJsonCount(10,'data')->assertDontSee('abilities')->assertDontSee($first);
        $id=$u->tokens()->where('id','!=',explode('|',$first)[0])->first()->id;$this->api('DELETE','/tokens/'.$id,token:$first)->assertOk();$this->assertSame(9,$u->tokens()->count());
    }
    public function test_me_daily_allowance_resets_at_amman_midnight():void {
        $this->travelTo(\Carbon\Carbon::parse('2026-11-13 23:59:59','Asia/Amman'));
        $u=$this->user();$access=$this->token($u);DB::table('scan_usages')->insert(['user_id'=>$u->id,'scan_type'=>'api/v1/scan/link','status'=>'completed','created_at'=>now('Asia/Amman')->utc(),'updated_at'=>now('Asia/Amman')->utc()]);
        $this->api('GET','/me',token:$access)->assertOk()->assertJsonPath('data.daily_used',1)->assertJsonPath('data.daily_remaining',99);
        $this->travel(1)->seconds();$this->api('GET','/me',token:$access)->assertOk()->assertJsonPath('data.daily_used',0)->assertJsonPath('data.daily_remaining',100);
        $this->travelBack();
    }
    public function test_mobile_transport_errors_and_query_credentials_are_consistent_without_accept_header():void {
        $this->get('/api/v1/me')->assertUnauthorized()->assertJsonPath('error.code','unauthenticated')->assertHeader('Cache-Control','no-store, private');
        $this->post('/api/v1/auth/google',['id_token'=>'PRIVATE_FORM_TOKEN'])->assertStatus(415)->assertDontSee('PRIVATE_FORM_TOKEN');
        $this->api('POST','/auth/google?id_token=PRIVATE_QUERY',['platform'=>'android'])->assertUnprocessable()->assertDontSee('PRIVATE_QUERY');
        $this->app['env']='production';$this->get('http://localhost/api/v1/me')->assertForbidden()->assertJsonPath('error.code','https_required');
    }
    public function test_openapi_matches_versioned_routes_and_contains_no_engine_or_expert_contract():void {
        $doc=json_decode(file_get_contents(base_path('../docs/OPENAPI_V1.json')),true,512,JSON_THROW_ON_ERROR);$this->assertSame('3.0.3',$doc['openapi']);
        foreach(['link','file','sms','qr','domain','email','breach'] as $type)$this->assertArrayHasKey('/scan/'.$type,$doc['paths']);
        foreach(['/me','/history','/devices','/reports','/auth/google','/auth/logout','/tokens'] as $path)$this->assertArrayHasKey($path,$doc['paths']);
        $this->get('/api/v1/openapi.json')->assertOk()->assertHeader('Cache-Control','no-store, private');
        $this->api('GET','/me')->assertUnauthorized()->assertJsonStructure(['error'=>['code','message'=>['ar','en']],'meta']);
        $this->assertSame(array_keys(require lang_path('ar/api.php')),array_keys(require lang_path('en/api.php')));
        $this->assertContains(null,$doc['components']['schemas']['Scan']['properties']['verdict']['enum']);
        $check=function($value)use(&$check,$doc){if(!is_array($value))return;if(isset($value['$ref'])){$name=basename($value['$ref']);$this->assertArrayHasKey($name,$doc['components']['schemas']);}foreach($value as $child)$check($child);};$check($doc);
    }
}
