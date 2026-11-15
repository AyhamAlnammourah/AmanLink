<?php

namespace App\Http\Controllers\Auth;

use App\Http\Controllers\Controller;
use App\Models\User;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Log;
use Laravel\Socialite\Facades\Socialite;
use Laravel\Socialite\Two\InvalidStateException;

class SocialiteController extends Controller
{
    public function redirectToGoogle(Request $request)
    {
        return $this->redirectToProvider($request, 'google');
    }

    public function redirectToFacebook(Request $request)
    {
        return $this->redirectToProvider($request, 'facebook');
    }

    private function redirectToProvider(Request $request, string $provider)
    {
        if (!config("services.$provider.client_id") || !config("services.$provider.client_secret")) {
            return redirect('/')->with('error', ucfirst($provider) . ' sign-in is not configured yet. Please contact the site administrator.');
        }

        // Switch local origin BEFORE creating OAuth state: cookies cannot cross hosts.
        $callback = parse_url(config("services.$provider.redirect"));
        $loopbacks = ['localhost', '127.0.0.1', '::1'];
        if (app()->environment('local')
            && in_array($request->getHost(), $loopbacks, true)
            && in_array($callback['host'] ?? '', $loopbacks, true)) {
            $host = $callback['host'];
            $host = str_contains($host, ':') ? "[$host]" : $host;
            $origin = ($callback['scheme'] ?? 'http') . '://' . $host
                . (isset($callback['port']) ? ':' . $callback['port'] : '');
            if ($request->getSchemeAndHttpHost() !== $origin) {
                return redirect()->away($origin . '/auth/' . $provider);
            }
        }

        $driver=Socialite::driver($provider);
        $reauth=app(\App\Services\Web\DataReauthentication::class);
        if($provider==='google' && $reauth->pending($request)) $driver->with(['prompt'=>'select_account']);
        $response=$driver->redirect();
        $reauth->bindState($request);
        return $response;
    }

    public function handleGoogleCallback(Request $request)
    {
        return $this->handleCallback($request, 'google');
    }

    public function handleFacebookCallback(Request $request)
    {
        return $this->handleCallback($request, 'facebook');
    }

    private function handleCallback(Request $request, string $provider)
    {
        $reauth=app(\App\Services\Web\DataReauthentication::class);
        $reauthPending=$reauth->pending($request);
        if ($request->has('error')) {
            if($reauthPending){$reauth->cancel($request);return redirect()->route('account.data')->with('error',__('rights.reauth_failed'));}
            return redirect('/')->with('error', 'Sign-in was cancelled or declined. You can try again when you are ready.');
        }
        if (!$request->filled('code')) {
            if($reauthPending){$reauth->cancel($request);return redirect()->route('account.data')->with('error',__('rights.reauth_failed'));}
            return redirect('/')->with('error', 'This sign-in link is incomplete. Please start again using the sign-in button.');
        }

        try {
            $socialUser = Socialite::driver($provider)->user();
            if($reauthPending){
                $ok=$reauth->finish($request,$socialUser,$provider);
                return redirect()->route('account.data')->with($ok?'success':'error',__($ok?'rights.reauth_success':'rights.reauth_failed'));
            }
            $email = $socialUser->getEmail();
            $providerId = $socialUser->getId();
            if (!$providerId || !filter_var($email, FILTER_VALIDATE_EMAIL)) {
                return redirect('/')->with('error', 'Your account did not share an email address. Please allow email access and try again.');
            }

            $user = User::withTrashed()->where('provider', $provider)->where('provider_id', $providerId)->first();
            if ($user?->trashed()) {
                if ($user->deletion_requested_at && $user->deletion_requested_at->lte(now()->subDays(14))) {
                    return redirect('/')->with('error', 'This account is deactivated and its restoration period has ended. Final cleanup must be enabled by the administrator before a new account can be created.');
                } else {
                    $user->restore();
                    $user->forceFill(['deletion_requested_at' => null])->save();
                    $request->session()->flash('success', 'Account restored. Scheduled deletion cancelled.');
                }
            }
            if (!$user) {
                $existing = User::withTrashed()->where('email', $email)->first();
                // Do not silently link distinct provider identities by email alone.
                if ($existing && ($existing->provider !== $provider || (string) $existing->provider_id !== (string) $providerId)) {
                    return redirect('/')->with('error', 'This email is already linked to another sign-in account. Please use the account you originally signed in with.');
                }
                $user = $existing ?? User::create([
                    'email' => $email,
                    'name' => $socialUser->getName() ?? $socialUser->getNickname() ?? 'User',
                    'provider' => $provider,
                    'provider_id' => $providerId,
                    'avatar' => $socialUser->getAvatar(),
                ]);
            }

            if ($provider === 'google') {
                $verified = ($socialUser->user['email_verified'] ?? $socialUser->user['verified_email'] ?? false) === true;
                $user->forceFill([
                    'email' => $email, 'email_verified_at' => $verified ? ($user->email_verified_at ?? now()) : null,
                    'avatar' => $socialUser->getAvatar(),
                    'name' => $socialUser->getName() ?: $user->name,
                ])->save();
            }
            if ($user->is_suspended) {
                return redirect('/')->with('error', 'This account is suspended. Please contact the administrator.');
            }
            Auth::login($user, true);
            $request->session()->regenerate();

            return $user->isAdmin() ? redirect()->route('admin.index') : redirect()->intended('/scan');
        } catch (InvalidStateException $e) {
            if($reauthPending){$reauth->cancel($request);return redirect()->route('account.data')->with('error',__('rights.reauth_failed'));}
            return redirect('/')->with('error', 'Your sign-in session expired or the site address changed. Please enable cookies and start sign-in again from this page.');
        } catch (\Throwable $e) {
            if($reauthPending){$reauth->cancel($request);return redirect()->route('account.data')->with('error',__('rights.reauth_failed'));}
            // HTTP exception messages can include OAuth tokens and client secrets.
            $failure = \App\Services\OAuthFailure::describe($e);
            $reference = strtolower(\Illuminate\Support\Str::random(10));
            app(\App\Services\SecurityAudit::class)->record('oauth.sign_in_failed', 'warning', ['provider' => $provider, 'exception_class' => get_class($e)]);

            return redirect('/')->with('error', str_replace('Google', ucfirst($provider), $failure['message']) . ' Reference: ' . $reference);
        }
    }

    public function devLogin(Request $request)
    {
        abort_unless(app()->environment('local') && config('app.debug'), 404);
        $user = User::firstOrCreate(
            ['email' => 'dev@amanlink.local'],
            ['name' => 'Local Developer', 'provider' => 'dev']
        );
        Auth::login($user, true);
        $request->session()->regenerate();

        return redirect('/scan');
    }

    public function logout(Request $request)
    {
        Auth::logout();
        $request->session()->invalidate();
        $request->session()->regenerateToken();

        return redirect('/');
    }
}
