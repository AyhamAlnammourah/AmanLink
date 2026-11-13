<?php
namespace Tests\Feature;
use App\Models\{User,ServiceCredential};
use App\Services\{EngineClient,EngineEndpoint,PublicDestination};
use App\Services\Scan\ScanGateway;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\{Http,Log,DB};
use Tests\TestCase;
final class SecurityHardeningTest extends TestCase {
 protected function setUp():void {parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();}
 private function member():User {$u=User::create(['name'=>'Security fixture','email'=>'security@example.test','provider'=>'google','provider_id'=>'synthetic-subject']);$u->forceFill(['email_verified_at'=>now(),'daily_scan_limit'=>100])->save();return $u;}
 public function test_headers_cover_success_json_errors_https_only_hsts_and_no_inline_scripts():void {
  $this->get('http://localhost/')->assertOk()->assertHeader('X-Content-Type-Options','nosniff')->assertHeader('Referrer-Policy','no-referrer')->assertHeader('X-Frame-Options','DENY')->assertHeaderMissing('Strict-Transport-Security');
  $https=$this->get('https://localhost/privacy')->assertOk()->assertHeader('Strict-Transport-Security','max-age=31536000');
  $csp=$https->headers->get('Content-Security-Policy');$this->assertStringContainsString("script-src 'self';",$csp);$this->assertStringNotContainsString("script-src 'self' 'unsafe-inline'",$csp);$this->assertStringContainsString("object-src 'none'",$csp);$this->assertStringContainsString('https://api.pwnedpasswords.com',$csp);$this->assertStringContainsString("form-action 'self' https://accounts.google.com",$csp);
  $this->get('/missing-security-page')->assertNotFound()->assertHeader('X-Content-Type-Options','nosniff');
  $this->actingAs($this->member())->postJson('/scan/link',['url'=>str_repeat('x',2001)])->assertUnprocessable()->assertHeader('Referrer-Policy','no-referrer');Http::assertNothingSent();
 }
 public function test_session_cookie_encryption_httponly_and_oauth_compatible_samesite():void {
  $this->assertTrue(config('session.encrypt'));$this->assertTrue(config('session.http_only'));$this->assertSame('lax',config('session.same_site'));
  $r=$this->get('/privacy');$cookies=$r->headers->getCookies();$session=collect($cookies)->first(fn($c)=>$c->getName()===config('session.cookie'));
  $this->assertNotNull($session);$this->assertTrue($session->isHttpOnly());$this->assertSame('lax',$session->getSameSite());
 }
 public function test_trusted_https_proxy_secures_response_cookies_but_untrusted_scheme_spoof_does_not_set_hsts():void {
  $r=$this->withServerVariables(['REMOTE_ADDR'=>'127.0.0.1'])->withHeaders(['X-Forwarded-Proto'=>'https'])->get('http://localhost/privacy')->assertOk()->assertHeader('Strict-Transport-Security');
  $cookies=$r->headers->getCookies();$this->assertNotEmpty($cookies);foreach($cookies as $cookie)$this->assertTrue($cookie->isSecure());
  $this->withServerVariables(['REMOTE_ADDR'=>'8.8.8.8'])->withHeaders(['X-Forwarded-Proto'=>'https'])->get('http://localhost/privacy')->assertOk()->assertHeaderMissing('Strict-Transport-Security');
 }
 public function test_real_csrf_check_rejects_missing_token_and_accepts_matching_token():void {
  $this->app->detectEnvironment(fn()=>'local');
  $this->post('/legal/requests/contact',['category'=>'technical','consent'=>1])->assertStatus(419)->assertHeader('X-Content-Type-Options','nosniff');
  $this->withSession(['_token'=>'synthetic-csrf'])->post('/legal/requests/contact',['_token'=>'synthetic-csrf','category'=>'technical','consent'=>1])->assertRedirect();
 }
 public function test_private_engine_endpoint_pins_dns_and_rejects_public_mixed_local_metadata_and_userinfo():void {
  foreach(['http://8.8.8.8:8000','http://169.254.169.254','http://0.0.0.0','https://user:pass@127.0.0.1','file:///tmp/socket'] as $url){config(['services.engine_url'=>$url]);try{app(EngineEndpoint::class)->options();$this->fail('Unsafe endpoint accepted');}catch(\RuntimeException $e){$this->assertNotEmpty($e->getMessage());}}
  config(['services.engine_url'=>'https://engine.internal:8000']);
  $endpoint=new class extends EngineEndpoint {protected function resolve(string $host):array{return ['10.0.0.2'];}};
  $options=$endpoint->options();$this->assertFalse($options['allow_redirects']);$this->assertTrue($options['verify']);$this->assertSame(['engine.internal:8000:10.0.0.2'],$options['curl'][CURLOPT_RESOLVE]);
  $mixed=new class extends EngineEndpoint {protected function resolve(string $host):array{return ['10.0.0.2','8.8.8.8'];}};
  $this->expectException(\RuntimeException::class);$mixed->options();
 }
 public function test_placeholder_engine_credentials_fail_before_any_request_or_secret_dispatch():void {
  config(['services.engine_secret'=>'changeme-amanlink-secret']);
  try{app(EngineClient::class)->request();$this->fail('Placeholder credential accepted');}catch(\RuntimeException $e){$this->assertStringNotContainsString('changeme',$e->getMessage());}
  Http::assertNothingSent();
 }
 public function test_engine_request_does_not_follow_redirects_or_use_proxy():void {
  Http::fake(['*'=>Http::response('',302,['Location'=>'https://attacker.example/'])]);
  $options=app(EngineClient::class)->request()->getOptions();$this->assertFalse($options['allow_redirects']);$this->assertSame('',$options['proxy']);$this->assertTrue($options['verify']);
  $response=app(EngineClient::class)->request()->get(app(EngineClient::class)->url('internal/status'));$this->assertSame(302,$response->status());Http::assertSentCount(1);
 }
 public function test_public_destination_rejects_all_nonpublic_and_transition_addresses():void {
  $guard=new PublicDestination;
  foreach(['127.0.0.1','10.0.0.1','192.168.1.1','169.254.169.254','100.64.0.1','224.0.0.1','::1','fc00::1','::ffff:127.0.0.1','64:ff9b::7f00:1','2002:7f00:1::'] as $ip)$this->assertFalse($guard->publicIp($ip),$ip);
  $this->assertTrue($guard->publicIp('8.8.8.8'));$this->assertTrue($guard->publicIp('2606:4700:4700::1111'));
  $public=new class extends PublicDestination {protected function resolve(string $host):array{return ['8.8.8.8'];}};
  $options=$public->options('https://oauth2.googleapis.com/token');$this->assertSame(['oauth2.googleapis.com:443:8.8.8.8'],$options['curl'][CURLOPT_RESOLVE]);$this->assertFalse($options['allow_redirects']);
 }
 public function test_oauth_guard_runs_before_redirect_handler_and_never_sends_credentials_to_redirect_target():void {
  $public=new class extends PublicDestination {protected function resolve(string $host):array{return ['8.8.8.8'];}};$this->app->instance(PublicDestination::class,$public);
  $seen=[];$mock=new \GuzzleHttp\Handler\MockHandler([new \GuzzleHttp\Psr7\Response(302,['Location'=>'https://attacker.example/']),new \GuzzleHttp\Psr7\Response(200)]);
  $stack=\GuzzleHttp\HandlerStack::create(function($r,$o)use(&$seen,$mock){$seen[]=$r;return $mock($r,$o);});
  $client=new \GuzzleHttp\Client(['handler'=>$stack]);\App\Auth\PublicOAuthTransport::guard($client);
  $r=$client->get('https://openidconnect.googleapis.com/v1/userinfo',['headers'=>['Authorization'=>'Bearer SYNTHETIC_FIXTURE']]);
  $this->assertSame(302,$r->getStatusCode());$this->assertCount(1,$seen);$this->assertSame('openidconnect.googleapis.com',$seen[0]->getUri()->getHost());
 }
 public function test_magic_bytes_and_dimensions_not_declared_extension_decide_image_uploads():void {
  $this->actingAs($this->member());$image=UploadedFile::fake()->createWithContent('pretend.png',"MZ harmless synthetic bytes");
  $this->postJson('/message/extract',['image'=>$image])->assertUnprocessable()->assertJsonValidationErrors('image');Http::assertNothingSent();
  $png=base64_decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAusB9Y9Zl1sAAAAASUVORK5CYII=');
  $this->assertTrue(\App\Services\Scan\UploadContent::image(UploadedFile::fake()->createWithContent('wrong.txt',$png)));
  $this->assertFalse(\App\Services\Scan\UploadContent::image(UploadedFile::fake()->create('large.png',5121,'image/png')));
 }
 public function test_email_headers_size_and_upload_stream_controls():void {
  $this->assertFalse(\App\Services\Scan\UploadContent::email(UploadedFile::fake()->createWithContent('fake.eml',"MZ\0not email")));
  $this->assertTrue(\App\Services\Scan\UploadContent::email(UploadedFile::fake()->createWithContent('fixture.eml',"From: test@example.test\r\nSubject: harmless\r\n\r\nbody")));
  Http::fake(['*'=>Http::response(['ok'=>true])]);$file=UploadedFile::fake()->createWithContent('harmless.exe','MZ harmless fixture');
  $r=app(ScanGateway::class)->upload('scan/file','file',$file);$this->assertTrue($r->successful());
 }
 public function test_ocr_and_auth_rate_limits_are_route_scoped_and_do_not_call_engine_when_blocked():void {
  $this->actingAs($this->member());
  for($i=0;$i<5;$i++)$this->postJson('/message/extract',[])->assertUnprocessable();
  $this->postJson('/message/extract',[])->assertStatus(429)->assertHeader('Retry-After');Http::assertNothingSent();
  for($i=0;$i<10;$i++)$this->get('/auth/google/callback')->assertRedirect();
  $this->get('/auth/google/callback')->assertStatus(429);$this->get('/auth/google')->assertRedirect();
 }
 public function test_admin_key_changes_require_verified_admin_and_recent_confirmation():void {
  $u=$this->member();config(['amanlink.admin_email'=>$u->email]);$this->actingAs($u)->put('/admin/providers/gemini',['secret'=>'SYNTHETIC_PRIVATE_KEY','enabled'=>1])->assertRedirect('/account/data');$this->assertSame(0,ServiceCredential::count());
  $this->verifiedExportSession($u);$this->put('/admin/providers/gemini',['secret'=>'short','enabled'=>'PRIVATE_INVALID','unknown_secret'=>'PRIVATE_UNKNOWN'])->assertSessionHasErrors()->assertSessionMissing('_old_input.secret')->assertSessionMissing('_old_input.enabled')->assertSessionMissing('_old_input.unknown_secret');
  $u->forceFill(['is_suspended'=>true])->save();$this->get('/admin')->assertForbidden();
 }
 public function test_exception_reporting_never_serializes_exception_text_or_context():void {
  $events=[];Log::listen(function($event)use(&$events){$events[]=['message'=>$event->message,'context'=>$event->context];});
  report(new \RuntimeException('PRIVATE_EXCEPTION_SECRET'));$this->assertNotEmpty($events);$this->assertStringNotContainsString('PRIVATE_EXCEPTION_SECRET',json_encode($events));
 }
 public function test_error_responses_never_show_exception_messages_headers_or_debug_traces():void {
  \Illuminate\Support\Facades\Route::get('/synthetic-security-error',fn()=>throw new \Symfony\Component\HttpKernel\Exception\HttpException(403,'PRIVATE_EXCEPTION_SECRET'));
  config(['app.debug'=>true]);$this->get('/synthetic-security-error')->assertForbidden()->assertDontSee('PRIVATE_EXCEPTION_SECRET')->assertDontSee('Stack trace')->assertHeader('Referrer-Policy','no-referrer');
  $this->getJson('/synthetic-security-error')->assertForbidden()->assertDontSee('PRIVATE_EXCEPTION_SECRET');
  $this->app->detectEnvironment(fn()=>'production');config(['app.debug'=>true]);$this->get('https://localhost/privacy')->assertOk();$this->assertFalse(config('app.debug'));
 }
 public function test_default_model_serialization_hides_remember_tokens_provider_subject_and_provider_keys():void {
  $u=$this->member();$u->forceFill(['remember_token'=>'SYNTHETIC_REMEMBER_SECRET'])->save();$this->assertArrayNotHasKey('remember_token',$u->toArray());$this->assertArrayNotHasKey('provider_id',$u->toArray());
  $key=ServiceCredential::create(['provider'=>'gemini','secret'=>'SYNTHETIC_PROVIDER_SECRET','enabled'=>true]);$this->assertArrayNotHasKey('secret',$key->toArray());
 }
}
