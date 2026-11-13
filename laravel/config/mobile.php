<?php
return [
    // ID-token aud values requested by each native app; no website-ID fallback.
    'google'=>[
        'android'=>['audience'=>env('GOOGLE_ANDROID_CLIENT_ID'),'presenter'=>env('GOOGLE_ANDROID_PRESENTER_ID')],
        'ios'=>['audience'=>env('GOOGLE_IOS_CLIENT_ID'),'presenter'=>env('GOOGLE_IOS_PRESENTER_ID')],
    ],
    'token_days'=>30,
    'max_tokens'=>10,
];
