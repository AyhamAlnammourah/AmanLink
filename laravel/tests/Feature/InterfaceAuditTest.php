<?php

namespace Tests\Feature;

use App\Models\ScanResult;
use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Illuminate\Support\Facades\Http;
use Tests\TestCase;

final class InterfaceAuditTest extends TestCase
{
    private function migrate(): void
    {
        $this->assertSame(0, $this->app->make(Kernel::class)->call('migrate', ['--force' => true]));
    }

    public function test_public_and_signed_in_pages_render_in_both_languages(): void
    {
        $this->migrate();
        $public = ['/', '/directory', '/call', '/report', '/privacy', '/terms', '/contact', '/about',
            '/about-the-project', '/faq', '/accessibility', '/report-fraud', '/how-we-judge'];
        $member = ['/scan', '/scan/link', '/scan/domain', '/scan/file', '/scan/qr', '/scan/email',
            '/scan/breach', '/scan/redirects', '/scan/auto', '/message', '/history', '/profile', '/profile/feedback',
            '/family', '/cases', '/account/data', '/privacy/image', '/safety',
            '/safety/voice', '/safety/phone', '/safety/learn', '/safety/settings', '/safety/takedown'];
        $user = User::create(['name' => 'Interface reviewer', 'email' => 'interface-reviewer@example.test']);
        $user->forceFill([
            'provider' => 'google', 'email_verified_at' => now(),
            'legal_version' => config('legal.version'), 'legal_accepted_at' => now(),
        ])->save();

        foreach (['en' => 'ltr', 'ar' => 'rtl'] as $locale => $direction) {
            $this->withSession(['web_locale' => $locale]);
            foreach ($public as $path) {
                $this->assertPage($path, $locale, $direction);
            }
        }

        $this->actingAs($user);
        foreach (['en' => 'ltr', 'ar' => 'rtl'] as $locale => $direction) {
            $this->withSession(['web_locale' => $locale]);
            foreach ($member as $path) {
                $this->assertPage($path, $locale, $direction);
            }
        }
    }

    public function test_administrative_views_share_a_readable_heading_in_both_languages(): void
    {
        $this->migrate();
        Http::fake(['*' => Http::response([], 503)]);
        $admin = User::create(['name' => 'Interface admin', 'email' => 'interface-admin@example.test']);
        config(['amanlink.admin_email' => $admin->email]);
        $this->actingAs($admin);
        $this->verifiedExportSession($admin);

        foreach (['en' => 'ltr', 'ar' => 'rtl'] as $locale => $direction) {
            $this->withSession(['web_locale' => $locale]);
            foreach (['/admin', '/admin/directory', '/admin/directory/create', '/admin/legal',
                '/admin/reports', '/admin/content', '/admin/evaluation', '/admin/evaluation/feedback'] as $path) {
                $this->assertPage($path, $locale, $direction);
            }
        }
    }

    public function test_profile_pagination_preserves_filters_with_one_control_group_in_each_language(): void
    {
        $this->migrate();
        $user = User::create(['name' => 'List reviewer', 'email' => 'list-reviewer@example.test']);
        foreach (range(1, 22) as $number) {
            ScanResult::create([
                'user_id' => $user->id, 'scan_type' => 'link', 'threat_level' => 'use_caution',
                'target' => null, 'summary' => 'Fixture metadata '.$number, 'details' => [],
            ]);
        }

        $this->actingAs($user);
        foreach (['en' => 'Page 2 of 3', 'ar' => 'صفحة 2 من 3'] as $locale => $label) {
            $this->withSession(['web_locale' => $locale]);
            $html = $this->get('/profile?type=link&level=use_caution&page=2')->assertOk()->getContent();
            $this->assertSame(1, substr_count($html, 'class="pagination"'));
            $this->assertStringContainsString($label, $html);
            $this->assertStringContainsString('rel="prev"', $html);
            $this->assertStringContainsString('rel="next"', $html);
            $this->assertStringContainsString('type=link&amp;level=use_caution&amp;page=3#history', $html);
            $this->assertStringNotContainsString('class="w-5 h-5"', $html);
        }
    }

    public function test_privacy_contents_target_real_sections_and_withdrawal_has_an_explicit_field(): void
    {
        $this->migrate();
        $user = User::create(['name' => 'Privacy reviewer', 'email' => 'privacy-reviewer@example.test']);
        $response = $this->actingAs($user)->get('/privacy?lang=ar')->assertOk()
            ->assertSee('class="content-panel legal-contents"', false)
            ->assertSee('href="#privacy-providers"', false)
            ->assertSee('id="privacy-providers"', false)
            ->assertSee('name="confirm" value="1" required', false)
            ->assertDontSee('onclick=', false);
        $this->assertSame(1, substr_count($response->getContent(), 'class="language-switch"'));
        $this->post('/legal/withdraw', ['lang' => 'ar', 'confirm' => '1'])->assertRedirect('/privacy?lang=ar');
        $this->assertGuest();
    }

    private function assertPage(string $path, string $locale, string $direction): void
    {
        $response = $this->get($path);
        $this->assertSame(200, $response->getStatusCode(), $path.' in '.$locale);
        $response->assertSee('<html lang="'.$locale.'" dir="'.$direction.'">', false);
        $html = $response->getContent();
        preg_match('/<main\b[^>]*>(.*?)<\/main>/s', $html, $main);
        $this->assertSame(1, preg_match_all('/<h1(?:\s[^>]*)?>[^<]*(?:<bdi>[^<]*<\/bdi>)?/u', $main[1] ?? ''), $path.' should have one main heading');
        $this->assertDoesNotMatchRegularExpression('/\bon(?:click|change|error)=/i', $main[1] ?? '', $path);
        $this->assertStringNotContainsString('class="legacy-page"', $html, $path);
    }
}
