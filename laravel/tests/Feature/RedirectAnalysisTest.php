<?php
namespace Tests\Feature;

use App\Models\{User,ConsentLog,ScanResult,ScanCase,ScanFeedback};
use App\Services\Scan\RedirectAnalysis;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\{DB,Http};
use Tests\TestCase;

final class RedirectAnalysisTest extends TestCase
{
    protected function setUp():void { parent::setUp();$this->app->make(Kernel::class)->call('migrate',['--force'=>true]);Http::preventStrayRequests(); }
    private function user():User { return User::create(['name'=>'Synthetic redirect tester','email'=>'redirect@example.test']); }
    private function report():array {return ['status'=>'complete','reason'=>'observed','hops'=>[['url'=>'https://example.com/?token=PRIVATE_TOKEN&x=%3Cscript%3Ealert(1)%3C/script%3E','http_status'=>200,'registered_domain'=>'example.com','technology_hints'=>[['technology'=>'nginx','source_header'=>'server']]]],'final_registered_domain'=>'example.com','body_bytes_read'=>0,'raw_body'=>'PRIVATE_BODY'];}

    public function test_auth_consent_and_validation_never_dispatch_or_flash_raw_inputs():void
    {
        $this->get('/scan/redirects')->assertRedirect('/');
        $this->actingAs($this->user())->from('/scan/redirects')->post('/scan/redirects',['url'=>'https://example.com/PRIVATE_INPUT','secret'=>'PRIVATE_UNKNOWN'])->assertSessionHasErrors('consent');
        $this->assertStringNotContainsString('PRIVATE_',json_encode(session()->all()));
        $this->post('/scan/redirects',['url'=>'file:///PRIVATE_INPUT','consent'=>1])->assertSessionHasErrors('url');
        Http::assertNothingSent();$this->assertSame(0,ConsentLog::count());
    }

    public function test_consent_receipt_precedes_request_results_are_escaped_redacted_not_persisted():void
    {
        $user=$this->user();
        Http::fake(function($r){$this->assertSame(1,ConsentLog::where('consent_type','lookup.redirects')->count());return Http::response($this->report());});
        $response=$this->actingAs($user)->post('/scan/redirects',['url'=>'https://example.com/PRIVATE_INPUT','consent'=>1]);
        $response->assertOk()->assertHeader('Cache-Control','no-store, private')->assertSee('example.com')->assertSee('Nginx')->assertSee('Server header')->assertSee('Unverified technology hints')->assertDontSee('PRIVATE_TOKEN')->assertDontSee('PRIVATE_BODY')->assertDontSee('feedback_payload')->assertDontSee('case_payload');
        $this->assertStringNotContainsString('href="https://example.com',$response->getContent());
        Http::assertSent(fn($r)=>str_ends_with($r->url(),'/extract/redirects')&&$r['user_consent']===true&&$r['url']==='https://example.com/PRIVATE_INPUT');
        foreach([ScanResult::class,ScanCase::class,ScanFeedback::class] as $model)$this->assertSame(0,$model::count());
        $this->assertSame(0,DB::table('scan_usages')->count());
        $this->assertStringNotContainsString('PRIVATE_',json_encode(session()->all()));
        $this->assertStringNotContainsString('PRIVATE_',json_encode(ConsentLog::first()->toArray()));
    }

    public function test_partial_or_engine_failure_never_invents_a_final_domain_or_verdict():void
    {
        $u=$this->user();$data=$this->report();$data['status']='inconclusive';$data['reason']='blocked_or_dns';
        Http::fake(['*'=>Http::sequence()->push($data)->push(['error'=>'PRIVATE_ERROR'],503)]);
        $this->actingAs($u)->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertOk()->assertViewHas('report',fn($r)=>$r['final_registered_domain']===null&&!isset($r['threat_level']))->assertSee('Incomplete');
        $this->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertStatus(503)->assertDontSee('PRIVATE_ERROR')->assertSee('unavailable');
    }

    public function test_malformed_engine_response_is_unavailable():void
    {
        $u=$this->user();$data=$this->report();$data['body_bytes_read']=100000;
        Http::fake(['*'=>Http::response($data)]);
        $this->actingAs($u)->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertStatus(503);
    }

    public function test_technology_hints_must_use_allowlisted_ids_and_matching_header_names():void
    {
        $u=$this->user();$data=$this->report();
        $sequence=Http::sequence();
        $data['hops'][0]['technology_hints']=[['technology'=>'unknown_product','source_header'=>'server']];
        $sequence->push($data);
        $this->actingAs($u)->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertStatus(503);
        $data['hops'][0]['technology_hints']=[['technology'=>'nginx','source_header'=>'x-powered-by']];
        $sequence->push($data);
        Http::fake(['*'=>$sequence]);
        $this->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertStatus(503);
    }

    public function test_receipt_failure_prevents_network_and_suspended_accounts_are_blocked():void
    {
        $u=$this->user();$u->forceFill(['is_suspended'=>true])->save();
        $this->actingAs($u)->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertForbidden();
        $u->forceFill(['is_suspended'=>false])->save();
        DB::listen(function($q){if(str_contains($q->sql,'insert into')&&str_contains($q->sql,'consent_logs'))throw new \RuntimeException('Synthetic consent failure');});
        $this->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertStatus(503);
        Http::assertNothingSent();
    }

    public function test_rtl_unchecked_optin_localized_loading_and_route_rate_limit():void
    {
        $u=$this->user();$this->actingAs($u)->post('/profile/language',['locale'=>'ar']);
        $body=$this->get('/scan/redirects')->assertOk()->assertSee('<html lang="ar" dir="rtl">',false)->assertSee('جارٍ تتبّع التحويلات…')->getContent();
        $this->assertDoesNotMatchRegularExpression('/name="consent"[^>]*checked/',$body);
        $this->assertSame(array_keys(require lang_path('ar/redirects.php')),array_keys(require lang_path('en/redirects.php')));
        $en=require lang_path('en/redirects.php');$this->assertSame(RedirectAnalysis::REASONS,array_keys($en['reasons']));
        for($i=0;$i<10;$i++)$this->post('/scan/redirects',['url'=>'https://example.com'])->assertSessionHasErrors('consent');
        $this->post('/scan/redirects',['url'=>'https://example.com','consent'=>1])->assertStatus(429);Http::assertNothingSent();
    }
}
