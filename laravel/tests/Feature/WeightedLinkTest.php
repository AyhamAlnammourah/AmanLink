<?php

namespace Tests\Feature;

use App\Models\User;
use App\Services\OfficialEntities;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Database\Schema\Blueprint;
use Tests\TestCase;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Schema;

class WeightedLinkTest extends TestCase
{
    public function createApplication()
    {
        $app = require __DIR__ . '/../../bootstrap/app.php';
        $app->make(Kernel::class)->bootstrap();
        return $app;
    }

    protected function setUp(): void
    {
        parent::setUp();
        $this->assertIsolatedDatabase();
        $this->app->make(Kernel::class)->call('migrate', ['--force' => true]);
        Http::preventStrayRequests();
        $this->actingAs(User::create(['name' => 'URL Test', 'email' => 'url@example.test']));
        auth()->user()->forceFill(['experience_level' => 'expert', 'experience_level_chosen_at' => now()])->save();
    }

    public function test_empty_verified_directory_does_not_invent_entities(): void
    {
        $snapshot=app(OfficialEntities::class)->snapshot();
        $this->assertSame('available',$snapshot['status']);
        $this->assertSame([],$snapshot['entities']);
        $this->assertFalse(Schema::hasTable('official_entities'));
    }

    public function test_normalized_directory_only_forwards_verified_sourced_records(): void
    {
        $user=auth()->user();
        $entity=\App\Models\Entity::create(['name_ar'=>'جهة اختبار','name_en'=>'Institution','type'=>'bank','country'=>'JO','scope'=>'local',
            'status'=>'verified','source_url'=>'https://institution.example.org/','verified_at'=>now(),'verified_by'=>$user->id]);
        $entity->domains()->create(['domain'=>'institution.example.org','kind'=>'website','source_url'=>'https://institution.example.org/',
            'status'=>'verified','verified_at'=>now(),'verified_by'=>$user->id]);
        $entity->domains()->create(['domain'=>'unverified.example.org','kind'=>'website','source_url'=>'https://institution.example.org/','status'=>'draft']);
        $snapshot=app(OfficialEntities::class)->snapshot();
        $this->assertCount(1,$snapshot['entities']);
        $this->assertSame(['institution.example.org'],$snapshot['entities'][0]['official_domains']);
        Http::fake(['*'=>Http::response(['ok'=>true])]);
        app(\App\Services\EngineClient::class)->request()->post('http://engine.test/scan/link',['url'=>'example.org']);
        Http::assertSent(fn($request)=>json_decode(base64_decode($request->header('X-Official-Entities')[0]),true)===$snapshot);
    }

    public function test_legacy_unsourced_table_is_not_used_for_directory_matching(): void
    {
        Schema::create('official_entities',fn(Blueprint $table)=>$table->string('name'));
        $this->assertSame([],app(OfficialEntities::class)->snapshot()['entities']);
    }

    public function test_weighted_evidence_renders_both_languages_and_escapes_labels(): void
    {
        $details = ['host' => 'example.org', 'lexical_score' => 4,
            'score_thresholds' => ['use_caution' => 3, 'potential_threat' => 10],
            'registry_source' => 'bundled_reference', 'features' => ['subdomain_depth' => 0, 'idn' => false],
            'weighted_signals' => [['id' => 'brand_path', 'weight' => 4, 'label' => 'Synthetic <script> label',
                'label_ar' => 'إشارة اسم جهة', 'explanation' => ['en' => 'Synthetic foreign path signal.', 'ar' => 'إشارة مسار مختلف للتجربة.'],
                'source' => 'Local rule test']]];
        Http::fake(['*' => Http::response(['scan_type' => 'link', 'threat_level' => 'use_caution',
            'summary' => 'Verify the destination.', 'summary_ar' => 'تحقّق من الوجهة.', 'indicators' => [], 'details' => $details])]);
        $this->post('/scan/link', ['url' => 'https://example.org/google'])->assertOk()
            ->assertSee('Local rule score')->assertSee('Weight: 4')->assertSee('Synthetic &lt;script&gt; label', false)
            ->assertDontSee('Synthetic <script> label', false)->assertSee('not an ML prediction');
        app()->setLocale('ar');
        $this->post('/scan/link', ['url' => 'https://example.org/google'])->assertOk()
            ->assertSee('إشارة اسم جهة')->assertSee('إشارة مسار مختلف للتجربة.')->assertSee('dir="rtl"', false);
    }
}
