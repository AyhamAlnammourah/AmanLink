<?php

namespace Tests\Feature;

use App\Models\CommunityReport;
use App\Models\Entity;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;

final class InterfaceInteractionTest extends TestCase
{
    private function migrate(): void
    {
        $this->assertSame(0, $this->app->make(Kernel::class)->call('migrate', ['--force' => true]));
    }

    public function test_verified_website_channel_keeps_its_full_destination_in_the_actions_only(): void
    {
        $this->migrate();
        $reviewer = User::create(['name' => 'Reviewer', 'email' => 'channels-reviewer@example.test']);
        $source = 'https://organization.example/reporting';
        $review = ['status' => 'verified', 'source_url' => $source, 'verified_at' => now(), 'verified_by' => $reviewer->id];
        $entity = Entity::create($review + ['name_en' => 'Reviewed organization', 'name_ar' => 'جهة للمراجعة',
            'type' => 'government', 'country' => 'JO', 'scope' => 'local']);
        $url = 'https://organization.example/reporting/'.str_repeat('long-destination/', 12).'?request=fraud&lang=en';
        $entity->channels()->create($review + ['kind' => 'website', 'value' => $url]);
        $entity->channels()->create(array_replace($review, ['kind' => 'website', 'value' => 'https://unreviewed.example/report', 'status' => 'draft']));

        foreach (['ar' => 'افتح صفحة الإبلاغ', 'en' => 'Open reporting page'] as $locale => $label) {
            $response = $this->get('/directory?lang='.$locale)->assertOk()
                ->assertSeeText($label)
                ->assertSee('href="'.e($url).'"', false)
                ->assertSee('data-directory-copy="'.e($url).'"', false)
                ->assertDontSeeText($url)
                ->assertDontSee('https://unreviewed.example/report', false);
            $this->assertSame(1, substr_count($response->getContent(), 'href="'.e($source).'"'));
        }
    }

    public function test_all_scanner_uploaders_keep_their_native_input_and_declared_limits(): void
    {
        $this->migrate();
        $user = User::create(['name' => 'Uploader', 'email' => 'interface-upload@example.test']);
        $this->actingAs($user);
        foreach ([
            '/message' => ['screenshot', 'image', '5242880'],
            '/scan/file' => ['file-input', 'file', '16777216'],
            '/scan/email' => ['email-file-input', 'file', '5242880'],
            '/scan/qr' => ['qr-image-input', 'image', '5242880'],
            '/privacy/image' => ['privacy-image', 'image', '5242880'],
        ] as $path => [$id, $name, $limit]) {
            $this->get($path)->assertOk()
                ->assertSee('data-upload-zone', false)
                ->assertSee('type="file" id="'.$id.'" name="'.$name.'"', false)
                ->assertSee('data-upload-limit="'.$limit.'"', false)
                ->assertSee('/js/upload.js', false);
        }
        $this->get('/scan/auto')->assertOk()->assertSee('data-smart-filename', false)
            ->assertSee('data-smart-remove', false)->assertSee('data-smart-drop', false);
    }

    public function test_call_assessment_renders_a_four_stage_progress_control_and_native_form(): void
    {
        $this->migrate();
        $response = $this->get('/call?lang=ar')->assertOk()
            ->assertSee('data-progress-label="الخطوة :current من :total"', false)
            ->assertSee('<progress max="4"', false)
            ->assertSee('name="asks[]"', false)
            ->assertSee('name="pressure"', false)
            ->assertSee('type="submit" data-call-submit', false);
        $this->assertSame(4, substr_count($response->getContent(), '<section class="call-question" data-call-step'));
        $this->assertSame(4, substr_count($response->getContent(), '<li data-call-stage>'));
    }

    public function test_message_category_can_be_reported_without_a_target(): void
    {
        $this->migrate();
        $this->from('/report')->post('/report', ['category' => 'message', 'consent' => '1'])->assertRedirect('/report');
        $report = CommunityReport::sole();
        $this->assertSame('message', $report->category);
        $this->assertSame('', $report->target);
        $this->assertSame('', $report->description);
    }
}
