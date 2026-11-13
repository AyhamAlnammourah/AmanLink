<?php
namespace Tests\Feature;
use Tests\TestCase;
final class ProductPassTest extends TestCase {
 public function test_upload_configuration_is_inherited_by_server_children():void {
  $ini=file_get_contents(base_path('../docker/php/conf.d/99-amanlink.ini'));
  $this->assertStringContainsString('upload_max_filesize=16M',$ini);
  $this->assertStringContainsString('post_max_size=18M',$ini);
  $launcher=file_get_contents(base_path('../start.ps1'));
  $this->assertStringContainsString('PHP_INI_SCAN_DIR',$launcher);
  $this->assertStringContainsString('SkipAccountCleanup',$launcher);
 }
 public function test_engine_diagnostics_distinguish_missing_refused_and_connected_without_credentials():void {
  config(['services.engine_secret'=>'']);$this->assertSame('not_configured',app(\App\Services\EngineDiagnostics::class)->inspect()['state']);
  config(['services.engine_secret'=>'synthetic-test-credential']);
  $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate',['--force'=>true]);
  \Illuminate\Support\Facades\Http::fake(['*'=>\Illuminate\Support\Facades\Http::response([],403)]);
  $this->assertSame('refused',app(\App\Services\EngineDiagnostics::class)->inspect()['state']);
  \Illuminate\Support\Facades\Http::swap(new \Illuminate\Http\Client\Factory);\Illuminate\Support\Facades\Http::fake(['*'=>\Illuminate\Support\Facades\Http::response(['providers'=>['gemini_api_key'=>true]])]);
  $d=app(\App\Services\EngineDiagnostics::class)->inspect();$this->assertTrue($d['connected']);$this->assertStringNotContainsString('synthetic-test-credential',json_encode($d));
 }
 public function test_universal_errors_keep_json_and_do_not_echo_input():void {
  $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate',['--force'=>true]);
  $u=\App\Models\User::create(['name'=>'QA','email'=>'errors@example.test']);
  \Illuminate\Support\Facades\Http::fake(['*'=>\Illuminate\Support\Facades\Http::response([],403)]);
  $r=$this->actingAs($u)->postJson('/scan/auto/detect',['text'=>'https://example.com/private-fixture']);
  $r->assertStatus(503)->assertJsonPath('code','rejected');$this->assertArrayHasKey('reference',$r->json());$this->assertStringNotContainsString('private-fixture',$r->getContent());
  $this->post('/scan/auto/detect',['text'=>'https://example.com'])->assertStatus(503)->assertSee(__('scan_service.rejected'));
 }
 public function test_new_reports_never_store_raw_message_or_description():void {
  $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate',['--force'=>true]);
  $this->post('/report',['category'=>'message','target'=>'private synthetic sentence','description'=>'private longer synthetic conversation','consent'=>'1'])->assertRedirect();
  $r=\App\Models\CommunityReport::firstOrFail();$this->assertSame('',$r->target);$this->assertSame('',$r->description);$this->assertSame('pending',$r->status);
 }
 public function test_legacy_sms_entry_redirects_to_unified_message_flow():void {
  $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate',['--force'=>true]);$u=\App\Models\User::create(['name'=>'QA','email'=>'merge@example.test']);
  $this->actingAs($u)->get('/scan/sms')->assertRedirect('/message');$this->get('/message')->assertOk();
 }
 public function test_public_navigation_has_language_and_grouped_footer():void {
  $this->get('/')->assertOk()->assertSee('footer-columns',false)->assertSee('nav-dropdown',false);
  $this->post('/language',['locale'=>'ar'])->assertRedirect();$this->get('/')->assertSee('dir="rtl"',false)->assertSee('افحص الآن');
 }
 public function test_design_tokens_and_home_hierarchy_are_consistent():void {
  $html=$this->get('/')->assertOk()->getContent();$this->assertLessThan(strpos($html,'id="tools"'),strpos($html,'id="how-it-works"'));
  $css=file_get_contents(public_path('css/app.css'));foreach(['--content:','--type-title:','--s8:','font-display:swap','prefers-reduced-motion',':focus-visible'] as $token)$this->assertStringContainsString($token,$css);
  $this->assertStringNotContainsString('Georgia',$css);
 }
 public function test_team_publication_requires_admin_and_permission_and_hides_unpublished():void {
  $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate',['--force'=>true]);$u=\App\Models\User::create(['name'=>'QA','email'=>'admin-content@example.test']);config(['amanlink.admin_email'=>$u->email]);$this->verifiedExportSession($u);$this->actingAs($u);
  $v=['name_ar'=>'عضو اختباري','name_en'=>'Synthetic member','role_ar'=>'التطوير','role_en'=>'Development','sort_order'=>0,'published'=>1];
  $this->post('/admin/content/team',$v)->assertSessionHasErrors('publication_consent');$this->assertSame(0,\App\Models\TeamMember::count());
  $this->post('/admin/content/team',$v+['publication_consent'=>1])->assertRedirect();$this->assertCount(1,app(\App\Services\Web\PublicContent::class)->team());
  $member=\App\Models\TeamMember::first();$v['published']=0;$this->put('/admin/content/team/'.$member->id,$v)->assertRedirect();$this->assertCount(0,app(\App\Services\Web\PublicContent::class)->team());
  $this->put('/admin/content/identity',['controller_ar'=>'جهة اختبارية','controller_en'=>'Synthetic operator','contact_email'=>'contact@example.test'])->assertRedirect();$this->get('/contact?lang=en')->assertSee('contact@example.test');
  $this->assertSame(1,\App\Models\TeamMember::count());
 }
 public function test_call_rejects_contradictory_requests_before_engine_dispatch():void {
  $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate',['--force'=>true]);
  \Illuminate\Support\Facades\Http::preventStrayRequests();$this->post('/call',['sector'=>'bank','asks'=>['none','otp'],'pressure'=>'urgent'])->assertSessionHasErrors('asks');
  $this->get('/call')->assertOk()->assertSee('data-call-step',false)->assertSee('js/call.js');
 }
}


