<?php

namespace Tests\Feature;

use App\Models\User;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Support\Facades\Http;
use Laravel\Socialite\Facades\Socialite;
use Laravel\Socialite\Two\GoogleProvider;
use Laravel\Socialite\Two\User as SocialUser;

class AuthenticationTest extends TestCase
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
        $this->assertSame(0, $this->app->make(Kernel::class)->call('migrate', ['--force' => true]));
        config([
            'services.google.client_id' => 'test.apps.googleusercontent.com',
            'services.google.client_secret' => 'test-secret',
            'services.google.redirect' => 'http://localhost:8080/auth/google/callback',
        ]);
    }

    public function test_guests_are_redirected_home_and_intended_destination_is_preserved(): void
    {
        $this->get('/scan/link')->assertRedirect('/');
        $this->assertStringEndsWith('/scan/link', session('url.intended'));
        $this->get('/history')->assertRedirect('/');
        $this->getJson('/scan')->assertUnauthorized();
    }

    public function test_homepage_is_a_public_landing_and_scan_tools_require_sign_in(): void
    {
        $response = $this->get('/')->assertOk()
            ->assertSeeText('Something look suspicious?')->assertSeeText('Example of a suspicious text')
            ->assertSee('Sign in to get started')
            ->assertSee(route('auth.google'), false)
            ->assertDontSee('data-smart-entry', false)
            ->assertDontSee('/scan/link', false);

        foreach (['/scan/link', '/scan/file', '/scan/qr', '/scan/domain', '/scan/email', '/scan/breach', '/message'] as $path) {
            $this->get($path)->assertRedirect('/');
        }
    }

    public function test_missing_credentials_return_a_friendly_error(): void
    {
        config(['services.google.client_secret' => '']);
        $this->get('/auth/google')->assertRedirect('/')->assertSessionHas('error');
    }

    public function test_local_alias_switches_origin_before_creating_oauth_state(): void
    {
        $this->app->detectEnvironment(fn () => 'local');
        $this->get('http://127.0.0.1:8080/auth/google')
            ->assertRedirect('http://localhost:8080/auth/google')->assertSessionMissing('state');
    }

    public function test_google_redirect_has_configured_callback_and_session_state(): void
    {
        $response = $this->get('http://localhost:8080/auth/google')->assertRedirect();
        $location = $response->headers->get('Location');
        $this->assertSame('accounts.google.com', parse_url($location, PHP_URL_HOST));
        parse_str(parse_url($location, PHP_URL_QUERY), $query);
        $this->assertSame(config('services.google.redirect'), $query['redirect_uri']);
        $this->assertNotEmpty($query['state']);
        $this->assertSame($query['state'], session('state'));
    }

    public function test_cancelled_and_incomplete_callbacks_do_not_authenticate(): void
    {
        $this->get('/auth/google/callback?error=access_denied')->assertRedirect('/')->assertSessionHas('error');
        $this->get('/auth/google/callback')->assertRedirect('/')->assertSessionHas('error');
        $this->assertGuest();
    }

    public function test_invalid_oauth_state_is_rejected_before_network_requests(): void
    {
        $this->get('/auth/google/callback?code=fake&state=wrong')->assertRedirect('/')
            ->assertSessionHas('error', fn ($error) => str_contains($error, 'session expired'));
        $this->assertGuest();
    }

    private function fakeProvider(?string $email = 'tester@example.com', string $id = 'google-123'): void
    {
        $socialUser = (new SocialUser)->map(['id' => $id, 'email' => $email, 'name' => 'Test User', 'avatar' => null]);
        $provider = $this->createMock(GoogleProvider::class);
        $provider->method('user')->willReturn($socialUser);
        $manager = new class($provider) {
            public function __construct(private $provider) {}
            public function driver($name) { return $this->provider; }
        };
        Socialite::swap($manager);
    }

    public function test_successful_callback_creates_user_and_restores_intended_page(): void
    {
        $this->fakeProvider();
        $this->withSession(['url.intended' => '/scan/link'])->get('/auth/google/callback?code=test')->assertRedirect('/scan/link');
        $this->assertAuthenticated();
        $this->assertDatabaseHas('users', ['email' => 'tester@example.com', 'provider_id' => 'google-123']);
        foreach (['/scan', '/history', '/scan/link', '/scan/file', '/scan/sms', '/scan/qr', '/scan/domain', '/scan/email', '/scan/breach'] as $page) {
            if ($page === '/scan/sms') $this->get($page)->assertRedirect('/message');
            else $this->get($page)->assertOk();
        }
    }

    public function test_missing_provider_email_cannot_create_a_user(): void
    {
        $this->fakeProvider(null);
        $this->get('/auth/google/callback?code=test')->assertRedirect('/')->assertSessionHas('error');
        $this->assertGuest();
        $this->assertDatabaseCount('users', 0);
    }

    public function test_distinct_provider_identities_are_not_silently_linked_by_email(): void
    {
        User::create(['name' => 'Existing', 'email' => 'tester@example.com', 'provider' => 'facebook', 'provider_id' => 'fb-123']);
        $this->fakeProvider();
        $this->get('/auth/google/callback?code=test')->assertRedirect('/')->assertSessionHas('error');
        $this->assertGuest();
        $this->assertDatabaseCount('users', 1);
    }

    public function test_logout_clears_authentication_and_session(): void
    {
        $user = User::create(['name' => 'Tester', 'email' => 'tester@example.com']);
        $this->actingAs($user)->withSession(['private-marker' => 'test'])->post('/auth/logout')->assertRedirect('/')->assertSessionMissing('private-marker');
        $this->assertGuest();
    }

    public function test_development_login_is_unavailable_outside_local_debug(): void
    {
        $this->post('/auth/dev-login')->assertNotFound();
    }

    public function test_oauth_http_clients_keep_tls_verification_enabled(): void
    {
        foreach (['google', 'facebook'] as $provider) {
            $this->assertTrue(config("services.$provider.guzzle.verify"));
            $this->assertGreaterThan(0, config("services.$provider.guzzle.timeout"));
            if (PHP_OS_FAMILY === 'Windows' && defined('CURLSSLOPT_NATIVE_CA') && !ini_get('curl.cainfo')) {
                $this->assertSame(CURLSSLOPT_NATIVE_CA, config("services.$provider.guzzle.curl")[CURLOPT_SSL_OPTIONS]);
            }
        }
    }

    public function test_scan_bridge_uses_configured_secret_and_keeps_external_checks_opt_in(): void
    {
        config(['services.engine_url' => 'http://127.0.0.1:8000', 'services.engine_secret' => 'test-bridge-secret']);
        Http::preventStrayRequests();
        Http::fake(['http://127.0.0.1:8000/scan/link' => Http::response([
            'scan_type' => 'link', 'threat_level' => 'no_warning',
            'summary' => 'No immediate red flags.', 'indicators' => [],
            'details' => ['checked_externally' => false],
        ])]);
        $user = User::create(['name' => 'Scanner', 'email' => 'scanner@example.com']);
        $this->actingAs($user)->post('/scan/link', ['url' => 'https://example.com'])
            ->assertOk()->assertSee('No Clear Warning Signs')->assertSee('does not guarantee safety');
        Http::assertSent(fn ($request) => $request->url() === 'http://127.0.0.1:8000/scan/link'
            && $request->hasHeader('X-Engine-Secret', 'test-bridge-secret')
            && $request['user_consent'] === false);
        $this->assertDatabaseHas('scan_results', ['user_id' => $user->id, 'scan_type' => 'link']);
    }

    public function test_offline_engine_has_a_clear_recoverable_error(): void
    {
        Http::fake(fn () => throw new \Illuminate\Http\Client\ConnectionException('synthetic private connection details'));
        $user = User::create(['name' => 'Scanner', 'email' => 'scanner@example.com']);
        $this->actingAs($user)->post('/scan/link', ['url' => 'https://example.com'])
            ->assertStatus(503)->assertSee('engine is offline')->assertDontSee('synthetic private connection details');
        $this->assertDatabaseCount('scan_results', 0);
    }

    public function test_unreadable_engine_response_is_not_saved_as_a_result(): void
    {
        Http::fake(['*' => Http::response('not JSON', 200)]);
        $user = User::create(['name' => 'Scanner', 'email' => 'scanner@example.com']);
        $this->actingAs($user)->post('/scan/link', ['url' => 'https://example.com'])
            ->assertStatus(502)->assertSee('unreadable result');
        $this->assertDatabaseCount('scan_results', 0);
    }

    public function test_invalid_engine_input_response_handles_structured_validation_details(): void
    {
        Http::fake(['*' => Http::response(['detail' => [['msg' => 'Field required']]], 422)]);
        $user = User::create(['name' => 'Scanner', 'email' => 'scanner@example.com']);
        $this->actingAs($user)->post('/scan/link', ['url' => 'https://example.com'])
            ->assertStatus(502)->assertSee('could not read this input');
    }
}
