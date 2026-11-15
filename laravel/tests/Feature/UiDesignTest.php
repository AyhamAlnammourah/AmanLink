<?php

namespace Tests\Feature;

use Tests\TestCase;

/**
 * Front-end design regression tests. These assert view source and rendered HTML
 * only; no controller, service, migration, engine, or .env file is modified.
 */
final class UiDesignTest extends TestCase
{
    private const REBUILT_PAGES = [
        'fraud/call.blade.php',
        'legal/page.blade.php',
        'message/index.blade.php',
        'safety/report.blade.php',
        'scan/breach.blade.php',
        'scan/email.blade.php',
        'scan/file.blade.php',
        'scan/history.blade.php',
        'scan/link.blade.php',
        'scan/qr.blade.php',
        'scan/sms.blade.php',
    ];

    private function css(): string
    {
        return file_get_contents(public_path('css/app.css'));
    }

    private function viewSource(string $relative): string
    {
        return file_get_contents(resource_path('views/'.$relative));
    }

    private function allBlade(): array
    {
        $files = [];
        $iterator = new \RecursiveIteratorIterator(
            new \RecursiveDirectoryIterator(resource_path('views'))
        );
        foreach ($iterator as $file) {
            if ($file->isFile() && str_ends_with($file->getFilename(), '.blade.php')) {
                $files[$file->getPathname()] = file_get_contents($file->getPathname());
            }
        }
        return $files;
    }

    public function test_html_root_direction_and_language_follow_the_active_locale(): void
    {
        $layout = $this->viewSource('layouts/app.blade.php');
        $this->assertStringContainsString('lang="{{ app()->getLocale() }}"', $layout);
        $this->assertStringContainsString("dir=\"{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}\"", $layout);
        $this->assertStringContainsString('@hasSection(\'title\')', $layout, 'Default title must not render "AmanLink · AmanLink".');

        $error = $this->viewSource('errors/friendly.blade.php');
        $this->assertStringContainsString("dir=\"{{ app()->getLocale()==='ar'?'rtl':'ltr' }}\"", $error);
        $this->assertStringContainsString('name="theme-color" content="#FAF8F2"', $error);
        $this->assertStringContainsString('name="theme-color" content="#FAF8F2"', $layout, 'theme-color must match across layouts.');
    }

    public function test_rendered_home_uses_ltr_in_english_and_rtl_in_arabic(): void
    {
        $this->get('/')->assertOk()->assertSee('dir="ltr"', false)->assertSee('lang="en"', false);
        $this->post('/language', ['locale' => 'ar'])->assertRedirect();
        $this->get('/')->assertOk()->assertSee('dir="rtl"', false)->assertSee('lang="ar"', false);
    }

    public function test_rebuilt_pages_have_a_heading_in_the_shared_interface_frame(): void
    {
        foreach (self::REBUILT_PAGES as $page) {
            $html = $this->viewSource($page);
            $this->assertStringContainsString('class="interface-page', $html, $page);
            $this->assertMatchesRegularExpression('/<header class="interface-heading">[\s\S]*?<h1>/', $html, $page);
        }
    }

    public function test_localized_pages_do_not_force_one_document_direction(): void
    {
        foreach ($this->allBlade() as $path => $html) {
            $this->assertStringNotContainsString('dir="rtl"', $html, basename($path));
            $this->assertStringNotContainsString('__(__(', $html, basename($path));
        }
    }

    public function test_smart_result_uses_the_active_language_and_visible_state_markers(): void
    {
        $html = $this->viewSource('smart/result.blade.php');
        $this->assertStringContainsString('class="interface-page result-workspace" data-tone=', $html);
        $this->assertStringContainsString('class="result-state-mark"', $html);
        $this->assertStringNotContainsString("'ar' ? 'ltr' : 'rtl'", $html, 'Direction expression was inverted.');
        $this->assertStringNotContainsString("'ar' ? 'High-Risk Deceptive Content Identified'", $html, 'Result subtitle showed the wrong language.');
        $this->assertStringNotContainsString('<span></span>', $html, 'Empty icon containers remain.');
        $this->assertSame(1, substr_count($html, 'class="recommended-action"'), 'Duplicate recommended-action block.');
        $this->assertStringContainsString('</section>', $html);
        $this->assertStringContainsString('dir="ltr"', $html, 'Technical payload must stay LTR.');
    }

    public function test_latin_data_fields_are_isolated_as_ltr(): void
    {
        foreach (['scan/link.blade.php', 'scan/domain.blade.php', 'scan/breach.blade.php'] as $page) {
            $html = $this->viewSource($page);
            $this->assertStringContainsString('dir="ltr"', $html, $page.' must isolate Latin input.');
            $this->assertStringContainsString('class="ltr-data"', $html, $page.' must isolate Latin input.');
        }
        $this->assertStringContainsString('dir="ltr" lang="en"', $this->viewSource('components/qr-comparison.blade.php'));
        $this->assertStringNotContainsString('href="tel:192" dir="rtl"', $this->viewSource('fraud/call.blade.php'));
    }

    public function test_single_language_copy_and_empty_widgets_are_fixed(): void
    {
        $this->assertStringContainsString("__('What should I do now?')", $this->viewSource('components/incident-guide.blade.php'));
        $this->assertStringNotContainsString('<span>ماذا أفعل الآن؟</span>', $this->viewSource('components/incident-guide.blade.php'));

        $settings = $this->viewSource('safety/settings.blade.php');
        $this->assertStringContainsString('data-font-preview', $settings);
        $this->assertStringNotContainsString('This link is safe for banking', $settings);

        $report = $this->viewSource('safety/report.blade.php');
        $this->assertStringContainsString('data-report-reference', $report);
        $this->assertStringContainsString("'report-fraud'", $report);

        $comparison = $this->viewSource('components/qr-comparison.blade.php');
        $this->assertStringContainsString("__('The visible text and QR name different domains.')", $comparison);
        $this->assertStringContainsString("__('A QR destination was decoded; there is no visible link to compare.')", $comparison);

        foreach (['scan/history.blade.php'] as $page) {
            $html = $this->viewSource($page);
            $this->assertStringContainsString('class="state-mark state-mark--', $html);
            $this->assertStringNotContainsString("@if(\$isThreat)\n\n", $html, $page.' still has an empty icon block.');
        }

        foreach ($this->allBlade() as $path => $html) {
            $this->assertStringNotContainsString('selected-file-name', $html, basename($path).' has a dead handler.');
            $this->assertStringNotContainsString('selected-qr-name', $html, basename($path).' has a dead handler.');
            $this->assertStringNotContainsString('selected-email-name', $html, basename($path).' has a dead handler.');
        }
        $this->assertStringContainsString('<x-file-picker', $this->viewSource('scan/qr.blade.php'));
    }

    public function test_stylesheet_fixes_contrast_print_direction_and_layout(): void
    {
        $css = $this->css();
        $this->assertSame(substr_count($css, '{'), substr_count($css, '}'), 'CSS braces must be balanced.');

        $this->assertStringContainsString('color-scheme:light;', $css);
        $this->assertStringContainsString('background:var(--ink);border-color:var(--ink);color:var(--paper)', $css);
        $this->assertStringNotContainsString('.signal-orbit', $css);
        $this->assertStringNotContainsString('#0A1028', $css);

        // Print: light paper instead of black text on a dark surface.
        $this->assertStringContainsString('color-scheme:light;background:#fff!important;color:#111!important', $css);
        $this->assertStringNotContainsString('body{background:var(--surface);color:#000}', $css);

        // Direction and reading order.
        $this->assertStringContainsString('html[dir=rtl] .dir-arrow{transform:scaleX(-1)}', $css);
        $this->assertStringContainsString('.pagination-current', $css);
        $this->assertStringContainsString('.ltr-data,input[dir=ltr]', $css);
        $this->assertStringContainsString('.legal-contents a', $css);
        $this->assertStringContainsString('.result-workspace{display:grid;gap:1rem', $css);
        $this->assertStringContainsString('.state-mark--potential_threat', $css);
        $this->assertStringContainsString('.upload-zone:focus-within', $css);
    }

    public function test_directory_lists_only_published_entities_with_sources_in_each_locale(): void
    {
        $this->assertSame(0, $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate', ['--force' => true]));
        $reviewer = \App\Models\User::create(['name' => 'Reviewer', 'email' => 'reviewer@example.test']);
        $review = ['country' => 'JO', 'scope' => 'local', 'status' => 'verified',
            'source_url' => 'https://source.example/', 'verified_at' => now(), 'verified_by' => $reviewer->id];
        $bank = \App\Models\Entity::create($review + ['name_en' => 'Test bank', 'name_ar' => 'بنك الاختبار', 'type' => 'bank']);
        \App\Models\Entity::create($review + ['name_en' => 'Test Ministry', 'name_ar' => 'وزارة الاختبار', 'type' => 'government']);
        \App\Models\Entity::create($review + ['name_en' => 'Test Carrier', 'name_ar' => 'شركة الاختبار', 'type' => 'telecom']);
        \App\Models\Entity::create(array_replace($review, ['name_en' => 'Unpublished entry', 'name_ar' => 'جهة غير منشورة', 'type' => 'bank', 'status' => 'draft']));
        $bank->phones()->create([
            'number' => '+96260000000', 'purpose' => 'Public line', 'status' => 'verified',
            'source_url' => 'https://source.example/phone', 'verified_at' => now(), 'verified_by' => $reviewer->id,
        ]);

        $listing = $this->get('/directory?lang=en')->assertOk()
            ->assertSeeText('Official contacts')->assertSeeText('Test bank')->assertSeeText('Test Carrier')
            ->assertDontSeeText('Unpublished entry')->assertDontSee('onclick=', false)
            ->assertSee('tel:+96260000000', false)->assertSee('https://source.example/phone', false);
        $this->assertSame(3, substr_count($listing->getContent(), 'class="directory-card"'));

        $this->get('/directory?lang=ar&type=bank&q='.urlencode('الاختبار'))->assertOk()
            ->assertSee('dir="rtl"', false)->assertSeeText('بنك الاختبار')
            ->assertDontSeeText('وزارة الاختبار')->assertDontSeeText('Unpublished entry');
        $this->from('/directory')->post('/directory/'.$bank->id.'/report', ['reason' => 'wrong_phone'])
            ->assertRedirect('/directory');
        $this->assertDatabaseHas('directory_error_reports', ['entity_id' => $bank->id, 'reason' => 'wrong_phone']);
    }

    public function test_account_shortcuts_and_practice_are_available_in_arabic(): void
    {
        $this->assertSame(0, $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate', ['--force' => true]));
        $user = \App\Models\User::create(['name' => 'UI reviewer', 'email' => 'ui-review@example.test']);
        $this->actingAs($user)->post('/language', ['locale' => 'ar'])->assertRedirect();

        $profile = $this->get('/profile')->assertOk()->assertSeeText('حسابي')
            ->assertSeeText('التقارير المحفوظة')->assertSeeText('التدرّب على كشف الاحتيال');
        foreach (['cases.index', 'safety.game', 'family.index', 'account.data', 'auth.logout'] as $route) {
            $profile->assertSee(route($route), false);
        }

        $this->get('/safety/learn')->assertOk()->assertSeeText('سيُغلق حسابك اليوم.')
            ->assertDontSeeText('Your account closes today.');
        $this->from('/safety/learn')->post('/safety/learn', ['question' => 'otp-request', 'answer' => 'scam'])
            ->assertRedirect('/safety/learn');
        $this->get('/safety/learn')->assertOk()->assertSeeText('إجابة صحيحة.')
            ->assertSeeText('مشاركة رمز التحقق')->assertSeeText('لا تشارك هذا الرمز مع أحد.');
        $this->assertDatabaseHas('learning_attempts', ['user_id' => $user->id, 'question_id' => 'otp-request', 'correct' => true]);
    }

    public function test_authenticated_specialist_scan_page_renders_in_both_directions(): void
    {
        $this->app->make(\Illuminate\Contracts\Console\Kernel::class)->call('migrate', ['--force' => true]);
        $user = \App\Models\User::create(['name' => 'UI reviewer', 'email' => 'ui-review@example.test']);

        $en = $this->actingAs($user)->get('/scan/link')->assertOk()->getContent();
        $this->assertStringContainsString('dir="ltr"', $en);
        $this->assertStringContainsString('class="interface-page scan-shell"', $en);
        $this->assertStringContainsString('Check a web address for impersonation', $en);
        $this->assertStringNotContainsString('dir="rtl"', $en);

        $this->post('/language', ['locale' => 'ar'])->assertRedirect();
        $ar = $this->actingAs($user)->get('/scan/link')->assertOk()->getContent();
        $this->assertStringContainsString('dir="rtl"', $ar);
        $this->assertStringContainsString('افحص عنوان الموقع بحثًا عن الانتحال', $ar);
        $this->assertStringContainsString('dir="ltr"', $ar);
        $this->assertStringContainsString('class="ltr-data"', $ar);
    }
}
