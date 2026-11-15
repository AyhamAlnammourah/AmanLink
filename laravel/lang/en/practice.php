<?php

return [
    'correct' => 'Correct.',
    'review' => 'Review this one.',
    'questions' => [
        'otp-request' => [
            'text' => 'Your account closes today. Send us the verification code you just received.',
            'why' => 'A request to send a verification code can give another person access to your account.',
        ],
        'otp-notice' => [
            'text' => 'Your verification code is 123456. Never share this code.',
            'why' => 'A code notice that tells you to keep the code private does not show a scam signal on its own. Verify the app and keep the code to yourself.',
        ],
        'prize-fee' => [
            'text' => 'You won a prize! Pay a processing fee now to claim it.',
            'why' => 'An unexpected prize that requires payment is a strong warning sign.',
        ],
        'meeting' => [
            'text' => 'Our project meeting is tomorrow at 10. See you at the library.',
            'why' => 'This example contains no request for money or private information. Verify the sender if you are unsure about a real message.',
        ],
        'host-trick' => [
            'text' => 'Sign in at https://google.com@destination.example to unlock your account.',
            'why' => 'The destination is destination.example, the domain after the @ sign.',
        ],
        'security-advice' => [
            'text' => 'If a caller asks for your password, hang up and call the number in your bank app.',
            'why' => 'The message tells you to keep your password private and contact the bank through its app.',
        ],
    ],
];
