<?php

return [
    'account_purge_enabled' => (bool) env('ACCOUNT_PURGE_ENABLED', false),
    'admin_email' => env('ADMIN_EMAIL', ''),
    'default_daily_limit' => 50,
    'initial_credits' => 100,
    'quota_timezone' => 'Asia/Amman',
    'providers' => [
        'virustotal' => ['label' => 'VirusTotal', 'setting' => 'virustotal_api_key', 'env' => 'VIRUSTOTAL_API_KEY'],
        'safe_browsing' => ['label' => 'Google Safe Browsing', 'setting' => 'safe_browsing_api_key', 'env' => 'SAFE_BROWSING_API_KEY'],
        'gemini' => ['label' => 'Google Gemini', 'setting' => 'gemini_api_key', 'env' => 'GEMINI_API_KEY'],
        'hibp' => ['label' => 'Have I Been Pwned', 'setting' => 'hibp_api_key', 'env' => 'HIBP_API_KEY'],
    ],
];
