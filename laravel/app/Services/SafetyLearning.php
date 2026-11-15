<?php

namespace App\Services;

class SafetyLearning
{
    public static function questions(): array
    {
        $answers = [
            'otp-request' => true,
            'otp-notice' => false,
            'prize-fee' => true,
            'meeting' => false,
            'host-trick' => true,
            'security-advice' => false,
        ];

        $questions = [];
        foreach ($answers as $id => $scam) {
            $questions[] = [
                'id' => $id,
                'text' => __("practice.questions.$id.text"),
                'scam' => $scam,
                'why' => __("practice.questions.$id.why"),
            ];
        }

        return $questions;
    }
}
