<?php
namespace App\Providers;
use Illuminate\Support\ServiceProvider;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Cache\RateLimiting\Limit;
class SafetyServiceProvider extends ServiceProvider
{
    public function boot(): void
    {
        RateLimiter::for('smart-detect',fn($r)=>$r->input('phase','detect')==='run'?Limit::none():[Limit::perMinute(5)->by('auto-detect-'.($r->user()?->id??'guest')),Limit::perMinute(20)->by('auto-detect-ip-'.hash('sha256',$r->ip()))]);
        RateLimiter::for('mobile-login',fn($r)=>Limit::perMinute(10)->by('mobile-login-'.hash('sha256',$r->ip())));
        RateLimiter::for('mobile-token',fn($r)=>[Limit::perMinute(60)->by('mobile-token-'.($r->user()?->currentAccessToken()?->id??'none')),Limit::perMinute(120)->by('mobile-account-'.($r->user()?->id??'none')),Limit::perMinute(180)->by('mobile-ip-'.hash('sha256',$r->ip()))]);
        RateLimiter::for('scans', fn ($r) => $r->isMethod('POST') ? [Limit::perMinute(20)->by('scan-total-'.($r->user()?->id??hash('sha256',$r->ip()))),Limit::perMinute(20)->by('scan-route-'.($r->user()?->id??'guest').'-'.$r->path()),Limit::perMinute(60)->by('scan-ip-'.hash('sha256',$r->ip()))] : Limit::none());
        RateLimiter::for('oauth', fn ($r) => Limit::perMinute(10)->by(hash('sha256',$r->ip()).'|'.$r->path()));
        RateLimiter::for('ocr',fn($r)=>[Limit::perMinute(5)->by('ocr-user-'.($r->user()?->id??'guest')),Limit::perMinute(30)->by('ocr-ip-'.hash('sha256',$r->ip()))]);
        RateLimiter::for('admin',fn($r)=>Limit::perMinute(60)->by('admin-'.($r->user()?->id??hash('sha256',$r->ip()))));
    }
}
