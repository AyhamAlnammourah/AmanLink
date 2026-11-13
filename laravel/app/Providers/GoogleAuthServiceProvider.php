<?php

namespace App\Providers;

use Illuminate\Support\ServiceProvider;
use Laravel\Socialite\Facades\Socialite;

class GoogleAuthServiceProvider extends ServiceProvider
{
    public function boot(): void
    {
        Socialite::extend('facebook', static fn($app)=>Socialite::buildProvider(\App\Auth\FacebookProvider::class,$app['config']['services.facebook']));
        Socialite::extend('google', static function ($app) {
            return Socialite::buildProvider(\App\Auth\GoogleProvider::class, $app['config']['services.google']);
        });
    }
}
