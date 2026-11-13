<?php

namespace Tests\Feature;

use App\Auth\GoogleProvider;
use App\Services\OAuthFailure;
use GuzzleHttp\Client;
use GuzzleHttp\Exception\RequestException;
use GuzzleHttp\Handler\MockHandler;
use GuzzleHttp\HandlerStack;
use GuzzleHttp\Psr7\Request as PsrRequest;
use GuzzleHttp\Psr7\Response;
use Illuminate\Contracts\Console\Kernel;
use Tests\TestCase;
use Illuminate\Http\Request;
use Laravel\Socialite\Facades\Socialite;
use Laravel\Socialite\Two\InvalidStateException;

class GoogleProviderTest extends TestCase
{
    public function createApplication()
    {
        $app = require __DIR__ . '/../../bootstrap/app.php';
        $app->make(Kernel::class)->bootstrap();
        return $app;
    }

    private function provider(array $responses, array &$requests): GoogleProvider
    {
        // Only mock DNS for these mocked HTTP exchanges; production always resolves/pins public IPs.
        $destination=$this->createMock(\App\Services\PublicDestination::class);
        $destination->method('options')->willReturn(['allow_redirects'=>false,'verify'=>true,'proxy'=>'','debug'=>false]);
        $this->app->instance(\App\Services\PublicDestination::class,$destination);
        $request = Request::create('http://localhost:8080/auth/google/callback', 'GET', ['code' => 'one-use-test-code', 'state' => 'test-state']);
        $request->setLaravelSession($this->app['session']->driver());
        $request->session()->put('state', 'test-state');
        $provider = new GoogleProvider($request, 'test-client', 'test-secret', 'http://localhost:8080/auth/google/callback', ['verify' => true]);
        $mock = new MockHandler($responses);
        $handler = HandlerStack::create(static function ($request, $options) use (&$requests, $mock) {
            $requests[] = $request;
            return $mock($request, $options);
        });
        return $provider->setHttpClient(new Client(['handler' => $handler]));
    }

    private function tokenResponse(): Response
    {
        return new Response(200, ['Content-Type' => 'application/json'], json_encode(['access_token' => 'synthetic-access-token', 'expires_in' => 3600, 'scope' => 'openid email profile']));
    }

    public function test_google_driver_is_registered_with_the_application_provider(): void
    {
        $this->assertInstanceOf(GoogleProvider::class, Socialite::driver('google'));
    }

    public function test_current_endpoints_and_transient_profile_retry_preserve_verified_identity(): void
    {
        $requests = [];
        $provider = $this->provider([
            $this->tokenResponse(), new Response(502),
            new Response(200, ['Content-Type' => 'application/json'], json_encode(['sub' => 'google-user-id', 'email' => 'admin@example.com', 'email_verified' => true, 'name' => 'Administrator'])),
        ], $requests);
        $user = $provider->user();
        $this->assertSame('google-user-id', $user->getId());
        $this->assertTrue($user->user['email_verified']);
        $this->assertCount(3, $requests);
        $this->assertSame('https://oauth2.googleapis.com/token', (string) $requests[0]->getUri());
        $this->assertSame('POST', $requests[0]->getMethod());
        $this->assertSame('https://openidconnect.googleapis.com/v1/userinfo', (string) $requests[1]->getUri());
        $this->assertSame('GET', $requests[2]->getMethod());
    }

    public function test_single_use_code_exchange_is_never_automatically_replayed(): void
    {
        $requests = [];
        $provider = $this->provider([new Response(502)], $requests);
        try {
            $provider->user();
            $this->fail('Expected token exchange failure.');
        } catch (RequestException $error) {
            $this->assertSame(502, $error->getResponse()->getStatusCode());
        }
        $this->assertCount(1, $requests);
    }

    public function test_permanent_profile_rejection_is_not_retried(): void
    {
        $requests = [];
        $provider = $this->provider([$this->tokenResponse(), new Response(401)], $requests);
        try {
            $provider->user();
            $this->fail('Expected profile rejection.');
        } catch (RequestException $error) {
            $this->assertSame(401, $error->getResponse()->getStatusCode());
        }
        $this->assertCount(2, $requests);
    }

    public function test_oauth_state_check_remains_enabled(): void
    {
        $requests = [];
        $provider = $this->provider([], $requests);
        $this->app['session']->driver()->put('state', 'different-state');
        try {
            $provider->user();
            $this->fail('Expected OAuth state rejection.');
        } catch (InvalidStateException $error) {
            $this->assertCount(0, $requests);
        }
    }

    public function test_error_diagnostics_keep_only_safe_status_and_category(): void
    {
        $error = new RequestException('private exception with token NEVER_LOG',
            new PsrRequest('POST', 'https://oauth2.googleapis.com/token?client_secret=NEVER_LOG'),
            new Response(400, [], json_encode(['error' => 'invalid_grant', 'error_description' => 'NEVER_LOG', 'access_token' => 'NEVER_LOG'])));
        $failure = OAuthFailure::describe($error);
        $this->assertSame('token_exchange', $failure['context']['phase']);
        $this->assertSame('invalid_grant', $failure['context']['provider_error']);
        $this->assertSame(400, $failure['context']['http_status']);
        $this->assertStringNotContainsString('NEVER_LOG', json_encode($failure));
    }

    public function test_non_json_gateway_failure_is_reported_without_echoing_its_body(): void
    {
        $error = new RequestException('private message', new PsrRequest('GET', 'https://openidconnect.googleapis.com/v1/userinfo'), new Response(503, [], '<html>private body</html>'));
        $failure = OAuthFailure::describe($error);
        $this->assertSame('profile', $failure['context']['phase']);
        $this->assertSame('provider_unavailable', $failure['context']['category']);
        $this->assertStringNotContainsString('private', json_encode($failure));
    }
}
