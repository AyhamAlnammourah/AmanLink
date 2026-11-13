<?php
namespace Tests\Feature;

use App\Models\{User, ScanCase};
use App\Services\Web\ScanPresentation;
use App\Services\Scan\ScanResultData;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\Http;
use Tests\TestCase;

class ExperienceLevelTest extends TestCase
{
    protected function setUp(): void
    {
        parent::setUp();
        $this->app->make(Kernel::class)->call('migrate', ['--force' => true]);
        Http::preventStrayRequests();
    }

    private function member(): User
    {
        return User::create(['name' => 'Experience fixture', 'email' => 'experience@example.test'])->refresh();
    }

    private function fixture(): array
    {
        return ['scan_type' => 'link', 'threat_level' => 'use_caution', 'summary' => 'TECHNICAL_FIXTURE_ONLY',
            'indicators' => [], 'evidence' => [['signal' => 'synthetic_rule', 'weight' => 4, 'source' => 'Synthetic test source',
                'explanation' => ['ar' => 'تفسير تجريبي فقط.', 'en' => 'Test evidence only.']]],
            'details' => ['dns' => ['status' => 'unavailable'], 'api_key' => 'NEVER_DISPLAY_FIXTURE',
                'note' => 'https://example.org/?access_token=HIDDEN_URL_FIXTURE',
                'sha256' => str_repeat('b', 64), 'external_apis_used' => []],
            'analysis' => ['rules_sha256' => str_repeat('a', 64)]];
    }

    public function test_default_question_is_skippable_and_asked_once(): void
    {
        $user = $this->member();
        $this->assertSame('normal', $user->experience_level);
        $this->actingAs($user)->get('/scan')->assertOk()->assertDontSee('data-experience-question', false);
        $this->from('/scan')->put('/profile/experience', ['intent' => 'skip'])->assertRedirect('/scan');
        $this->assertSame('normal', $user->fresh()->experience_level);
        $this->assertNotNull($user->fresh()->experience_level_chosen_at);
        $this->get('/scan')->assertOk()->assertDontSee('data-experience-question', false);
        Http::assertNothingSent();
    }

    public function test_preference_is_account_scoped_validated_and_does_not_spend_credits(): void
    {
        $user = $this->member();
        $other = User::create(['name' => 'Other', 'email' => 'other-experience@example.test'])->refresh();
        $this->actingAs($user)->put('/profile/experience', ['intent' => 'choose', 'experience_level' => 'expert', 'user_id' => $other->id])->assertRedirect();
        $this->assertSame('expert', $user->fresh()->experience_level);
        $this->assertSame('normal', $other->fresh()->experience_level);
        $this->assertSame(100, $user->fresh()->scan_credits);
        $this->put('/profile/experience', ['intent' => 'choose', 'experience_level' => 'administrator'])->assertSessionHasErrors('experience_level');
        $this->put('/profile/experience', ['intent' => 'choose', 'experience_level' => 'normal'])->assertRedirect();
        $this->assertSame('normal', $user->fresh()->experience_level);
        $this->get('/profile')->assertOk()->assertSee('name="experience_level"', false);
        $this->get('/safety/settings')->assertOk()->assertSee('name="experience_level"', false);
        Http::assertNothingSent();
    }

    public function test_guests_cannot_change_preferences(): void
    {
        $this->put('/profile/experience', ['intent' => 'choose', 'experience_level' => 'expert'])->assertRedirect('/');
        $this->post('/profile/language', ['locale' => 'ar'])->assertRedirect('/');
    }

    public function test_normal_and_expert_render_the_identical_result_without_mutating_it(): void
    {
        $user = $this->member();
        $fixture = $this->fixture();
        Http::fake(['*' => Http::response($fixture)]);
        $normal = $this->actingAs($user)->post('/scan/link', ['url' => 'example.org', 'experience_level' => 'expert'])->assertOk()
            ->assertSee('data-experience-mode="normal"', false)->assertSee('Recommended next step')
            ->assertDontSee('data-expert-json', false)->assertDontSee('TECHNICAL_FIXTURE_ONLY')
            ->assertDontSee('Synthetic test source')->assertDontSee('experience.js');
        $this->assertSame($fixture, $normal->viewData('result'));
        $user->forceFill(['experience_level' => 'expert'])->save();
        $expert = $this->post('/scan/link', ['url' => 'example.org'])->assertOk()
            ->assertSee('data-experience-mode="expert"', false)->assertSee('data-expert-json', false)
            ->assertSee('Synthetic test source')->assertSee('TECHNICAL_FIXTURE_ONLY')
            ->assertSee('Rules fingerprint')->assertSee('data-expert-export', false)
            ->assertDontSee('NEVER_DISPLAY_FIXTURE')->assertDontSee('HIDDEN_URL_FIXTURE');
        $this->assertSame($fixture, $expert->viewData('result'));
        $this->assertSame($fixture, (new ScanResultData($fixture))->toArray());
        $this->assertStringNotContainsString('data-expert-signals open', $expert->getContent());
        Http::assertSentCount(2); // One scan per explicit submit, none for rendering a mode.
    }

    public function test_missing_details_are_explicit_and_incomplete_never_looks_clean(): void
    {
        $fixture = $this->fixture();
        $fixture['threat_level'] = 'no_warning';
        $fixture['details'] = ['analysis_status' => 'inconclusive'];
        $view = app(ScanPresentation::class)->make($fixture, false);
        $this->assertSame('inconclusive', $view['tone']);
        $this->assertSame(__('experience.inconclusive'), $view['title']);
        $this->assertNull($view['json']);
        $fixture['evidence'] = [['signal' => 'returned_without_weight']];
        $expert = app(ScanPresentation::class)->make($fixture, true);
        $this->assertSame(__('experience.not_returned'), $expert['signals'][0]['weight']);
        $this->assertNull($expert['sections']['headers']);
    }

    public function test_exports_exclude_private_inputs_for_all_sensitive_scan_types(): void
    {
        foreach (['sms', 'message', 'email', 'qr', 'breach'] as $type) {
            $fixture = $this->fixture();
            $fixture['scan_type'] = $type;
            $fixture['details'] += ['raw_message' => 'PRIVATE_INPUT_FIXTURE', 'received_chain' => ['PRIVATE_HEADER_FIXTURE'],
                'full_url' => 'https://example.org/PRIVATE_QR_FIXTURE', 'breaches' => [['name' => 'PRIVATE_BREACH_FIXTURE']]];
            $export = app(ScanPresentation::class)->make($fixture, true)['export_json'];
            foreach (['PRIVATE_', 'HIDDEN_URL_FIXTURE', 'NEVER_DISPLAY_FIXTURE', 'TECHNICAL_FIXTURE_ONLY'] as $private) $this->assertStringNotContainsString($private, $export);
            $this->assertSame('metadata_only', json_decode($export, true)['export_scope']);
        }
    }

    public function test_arabic_language_choice_is_usable_rtl_and_keyboard_semantics_exist(): void
    {
        $user = $this->member();
        $this->actingAs($user)->post('/profile/language', ['locale' => 'ar'])->assertRedirect();
        $this->get('/scan')->assertOk()->assertSee('<html lang="ar" dir="rtl">', false)
            ->assertDontSee('data-experience-question', false);
        $this->get('/profile')->assertOk()->assertSee('<fieldset', false)->assertSee('<legend>', false);
        Http::fake(['*' => Http::response($this->fixture())]);
        $this->post('/scan/link', ['url' => 'example.org'])->assertOk()->assertSee('توخَّ الحذر')->assertSee('الخطوة التالية المقترحة');
        $this->post('/profile/language', ['locale' => 'en'])->assertRedirect();
        $this->get('/scan')->assertOk()->assertSee('<html lang="en" dir="ltr">', false);
    }

    public function test_normal_qr_retains_complete_non_clickable_destination(): void
    {
        $fixture = $this->fixture();
        $fixture['scan_type'] = 'qr';
        $url = 'https://example.org/'.str_repeat('x', 350);
        $fixture['details'] = ['qr_type' => 'URL', 'full_url' => $url];
        Http::fake(['*' => Http::response($fixture)]);
        $this->actingAs($this->member())->post('/scan/qr/decoded', ['payload' => $url])->assertOk()
            ->assertSee($url)->assertSee('data-qr-full-url', false)->assertDontSee('href="'.$url.'"', false);
    }

    public function test_normal_user_cannot_bypass_mode_to_download_case_json(): void
    {
        $user = $this->member();
        $this->verifiedExportSession($user);
        $snapshot = $this->fixture();
        $case = ScanCase::create(['user_id' => $user->id, 'capture_id' => (string) \Illuminate\Support\Str::uuid(),
            'title' => 'Test metadata', 'scan_type' => 'link', 'threat_level' => 'use_caution',
            'snapshot' => $snapshot, 'snapshot_sha256' => \App\Services\CaseReports::digest($snapshot)]);
        $this->actingAs($user)->get('/cases/'.$case->id)->assertOk()->assertDontSee('data-expert-json', false)->assertDontSee('TECHNICAL_FIXTURE_ONLY');
        $this->get('/cases/'.$case->id.'/download')->assertForbidden();
        $user->forceFill(['experience_level' => 'expert'])->save();
        $export = json_decode($this->get('/cases/'.$case->id.'/download')->assertOk()->streamedContent(), true);
        $this->assertSame('metadata_only', $export['export_scope']);
    }
}
