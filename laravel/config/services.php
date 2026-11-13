<?php

// Windows PHP builds using OpenSSL may have no CA bundle configured. Use the
// operating system's trusted roots instead; peer/hostname verification stays on.
$oauthHttpOptions = ['timeout' => 20, 'connect_timeout' => 10, 'verify' => true, 'allow_redirects'=>false, 'debug'=>false];
if (PHP_OS_FAMILY === 'Windows' && extension_loaded('curl')
    && defined('CURLSSLOPT_NATIVE_CA') && !ini_get('curl.cainfo')) {
    $oauthHttpOptions['curl'] = [CURLOPT_SSL_OPTIONS => CURLSSLOPT_NATIVE_CA];
}

return [

    /*
    |--------------------------------------------------------------------------
    | Third Party Services
    |--------------------------------------------------------------------------
    */

    // AmanLink Scanning Engine (FastAPI)
    'engine_url' => env('ENGINE_URL', 'http://127.0.0.1:8000'),
    'engine_secret' => env('ENGINE_API_SECRET', 'changeme-amanlink-secret'),

    // Google OAuth
    'google' => [
        'client_id' => env('GOOGLE_CLIENT_ID'),
        'client_secret' => env('GOOGLE_CLIENT_SECRET'),
        'redirect' => env('GOOGLE_REDIRECT_URI', rtrim(env('APP_URL', 'http://localhost:8080'), '/') . '/auth/google/callback'),
        'guzzle' => $oauthHttpOptions,
    ],

    // Facebook OAuth
    'facebook' => [
        'client_id' => env('FACEBOOK_CLIENT_ID'),
        'client_secret' => env('FACEBOOK_CLIENT_SECRET'),
        'redirect' => env('FACEBOOK_REDIRECT_URI', rtrim(env('APP_URL', 'http://localhost:8080'), '/') . '/auth/facebook/callback'),
        'guzzle' => $oauthHttpOptions,
    ],

];
