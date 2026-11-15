<?php
namespace Tests\Feature;

use App\Models\User;
use App\Models\CommunityReport;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Route;
use Laravel\Socialite\Facades\Socialite;
use Laravel\Socialite\Two\GoogleProvider;
use Laravel\Socialite\Two\User as SocialUser;

class MasterFeaturesTest extends TestCase
{
    public function createApplication() { $app=require __DIR__.'/../../bootstrap/app.php';$app->make(Kernel::class)->bootstrap();return $app; }
    protected function setUp():void {parent::setUp();$this->assertIsolatedDatabase();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests();}
    private function member(string $email='member@example.com'):User {$u=User::create(['name'=>'Test Member','email'=>$email,'provider'=>'google','provider_id'=>$email]);$u->forceFill(['email_verified_at'=>now()])->save();return $u->refresh();}
    public function test_safety_pages_render_and_preferences_are_account_scoped():void {
        $u=$this->member();$other=$this->member('other@example.com');$this->actingAs($u);
        foreach(['/safety','/safety/settings','/safety/voice','/safety/phone','/safety/learn','/safety/takedown','/privacy/image','/scan/qr'] as $path)$this->get($path)->assertOk();
        $this->put('/safety/settings',['font_scale'=>150,'simple_mode'=>1])->assertRedirect();$this->assertSame(150,$u->refresh()->font_scale);$this->assertSame(100,$other->refresh()->font_scale);
        $this->get('/safety/caregiver')->assertRedirect('/safety/settings');
        $this->get('/safety')->assertDontSee('Caregiver setup');
        $this->put('/safety/settings', ['font_scale' => 200, 'caregiver' => 1, 'setup_consent' => 1])->assertRedirect();
        $this->assertFalse($u->refresh()->auto_read);
        $this->assertFalse($u->simple_mode);
        $this->assertSame(200, $u->font_scale);
        $this->get('/safety/settings')->assertOk()->assertSee('data-font-scale="100"', false)->assertSee('Reset text to 100%');
        $u->forceFill(['simple_mode' => true, 'auto_read' => true])->save();
        $this->put('/safety/settings', ['reset_font' => 1])->assertRedirect('/safety/settings');
        $this->assertSame(100, $u->refresh()->font_scale);
        $this->assertTrue($u->simple_mode);
        $this->assertTrue($u->auto_read);
    }
    public function test_reports_are_anonymous_encrypted_pending_and_admin_reviewed():void {
        $description='Synthetic suspicious caller request, without personal information.';
        $this->post('/report',['category'=>'phone','target'=>'+1 (202) 555-0123','description'=>$description,'consent'=>1])->assertRedirect();
        $report=CommunityReport::firstOrFail();$this->assertSame('pending',$report->status);$this->assertSame('phone',$report->category);$this->assertSame('',$report->target);
        $this->assertStringNotContainsString($description,DB::table('community_reports')->value('description'));$this->assertArrayNotHasKey('user_id',$report->getAttributes());
        $user=$this->member();$this->actingAs($user)->get('/admin/reports')->assertForbidden();$this->put('/admin/reports/'.$report->id,['status'=>'approved'])->assertForbidden();
        config(['amanlink.admin_email'=>$user->email]);$this->get('/admin/reports')->assertOk();$this->put('/admin/reports/'.$report->id,['status'=>'approved'])->assertRedirect();$this->assertSame('approved',$report->refresh()->status);
        Http::fake(['*'=>Http::response(['normalized'=>'+12025550123','demo_fixture'=>false,'summary'=>'No external lookup','status'=>'unknown'])]);
        $this->post('/safety/phone',['phone'=>'+12025550123'])->assertOk()->assertViewHas('reports',1);
    }
    public function test_learning_answers_do_not_award_duplicate_points():void {
        $u=$this->member();$this->actingAs($u)->post('/safety/learn',['question'=>'otp-request','answer'=>'scam'])->assertRedirect();
        $this->post('/safety/learn',['question'=>'otp-request','answer'=>'scam'])->assertRedirect();
        $this->assertSame(1,DB::table('learning_attempts')->count());$this->get('/safety/learn')->assertOk()->assertViewHas('correct',1)->assertViewHas('streak',1);
    }
    public function test_image_processing_streams_download_without_history_storage():void {
        $this->actingAs($this->member());Http::fake(['*'=>Http::response('synthetic-clean-png',200,['Content-Type'=>'image/png'])]);
        $this->post('/privacy/image',['image'=>new UploadedFile(base_path('tests/Fixtures/message-screenshot.png'),'sample.png','image/png',null,true),'action'=>'scrub'])->assertOk()->assertHeader('Content-Type','image/png')->assertHeader('Cache-Control','no-store, private');
        $this->assertSame(0,DB::table('scan_results')->count());
    }
    public function test_simulator_is_a_draft_and_exports_are_private():void {
        $u=$this->member();$other=$this->member('other@example.com');
        foreach([[$u,'OWN EXPORT'],[$other,'OTHER PRIVATE EXPORT']] as [$member,$summary])\App\Models\ScanResult::create(['user_id'=>$member->id,'scan_type'=>'link','threat_level'=>'no_warning','summary'=>$summary]);
        $this->actingAs($u)->post('/safety/takedown',['target'=>'https://example.com','reason'=>'Synthetic evidence for a fictional exercise'])->assertOk()->assertSee('SIMULATION ONLY')->assertSee('NOT SENT');
        Http::assertNothingSent();
        $this->verifiedExportSession($u);
        $json=$this->get('/safety/export')->assertOk()->streamedContent();$this->assertCount(1,json_decode($json,true)['scans']);$this->assertStringNotContainsString('OTHER PRIVATE EXPORT',$json);$this->assertStringNotContainsString('OWN EXPORT',$json);
        $this->get('/safety/export?format=print')->assertOk()->assertSee(__('experience.summary.no_warning'))->assertDontSee('OTHER PRIVATE EXPORT');
    }
    public function test_404_and_500_pages_hide_exception_details_and_show_references():void {
        $this->get('/not-a-real-route')->assertNotFound()->assertSee('Reference:');
        Route::get('/test-failure',fn()=>throw new \RuntimeException('PRIVATE-ERROR-DETAIL'));
        $this->get('/test-failure')->assertStatus(500)->assertSee('Reference:')->assertDontSee('PRIVATE-ERROR-DETAIL');
    }
    public function test_scan_throttle_shows_countdown_without_debiting_rejected_requests():void {
        $u=$this->member();$this->actingAs($u);Http::fake(['*'=>Http::response(['scan_type'=>'link','threat_level'=>'no_warning','summary'=>'Test','indicators'=>[],'details'=>[]])]);
        for($i=0;$i<20;$i++)$this->post('/scan/link',['url'=>'example.com'])->assertOk();
        $this->post('/scan/link',['url'=>'example.com'])->assertStatus(429)->assertSee('data-cooldown',false)->assertHeader('Retry-After');$this->assertSame(80,$u->refresh()->scan_credits);
    }
    public function test_account_deactivation_and_google_restoration_within_grace_period():void {
        $u=$this->member();$this->actingAs($u)->delete('/safety/account',['confirm'=>1,'phrase'=>'DELETE'])->assertRedirect('/');$this->assertGuest();$this->assertTrue(User::withTrashed()->findOrFail($u->id)->trashed());
        $social=(new SocialUser)->map(['id'=>$u->provider_id,'email'=>$u->email,'name'=>'Restored','avatar'=>null]);$social->user=['email_verified'=>true];
        $provider=$this->createMock(GoogleProvider::class);$provider->method('user')->willReturn($social);Socialite::swap(new class($provider){public function __construct(private $p){}public function driver($name){return $this->p;}});
        $this->get('/auth/google/callback?code=synthetic')->assertRedirect('/scan');$this->assertFalse(User::withTrashed()->findOrFail($u->id)->trashed());$this->assertNull($u->refresh()->deletion_requested_at);
    }
    public function test_purge_only_removes_expired_explicit_deletions_and_cascades_owned_data():void {
        $expired=$this->member('expired@example.com');$recent=$this->member('recent@example.com');$active=$this->member('active@example.com');
        foreach([[$expired,15],[$recent,3]] as [$u,$days]){$u->forceFill(['deletion_requested_at'=>now()->subDays($days)])->save();$u->delete();}
        DB::table('learning_attempts')->insert(['user_id'=>$expired->id,'question_id'=>'test','correct'=>true,'created_at'=>now(),'updated_at'=>now()]);
        $this->assertSame(1,$this->app->make(Kernel::class)->call('accounts:purge'));
        $this->assertNotNull(User::withTrashed()->find($expired->id));
        $this->assertSame(0,$this->app->make(Kernel::class)->call('accounts:purge',['--confirm'=>true]));
        $this->assertNull(User::withTrashed()->find($expired->id));$this->assertNotNull(User::withTrashed()->find($recent->id));$this->assertNotNull(User::find($active->id));$this->assertSame(0,DB::table('learning_attempts')->count());
    }
    public function test_plain_targets_are_defanged_for_display():void {
        $this->assertSame('hxxps://example[.]com/login',\App\Services\OutputSafety::defang('https://example.com/login'));
    }
}
