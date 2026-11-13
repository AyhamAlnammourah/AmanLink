<?php
namespace App\Services;
class SafetyLearning {
    public static function questions(): array {return [
        ['id'=>'otp-request','text'=>'Your account closes today. Send us the OTP you just received.','scam'=>true,'why'=>'A request to send a verification code can give another person access to your account.'],
        ['id'=>'otp-notice','text'=>'Your verification code is 123456. Never share this code.','scam'=>false,'why'=>'An ordinary code notice with advice not to share is not itself evidence of a scam. Verify the app and do not share the code.'],
        ['id'=>'prize-fee','text'=>'You won a prize! Pay a processing fee now to claim it.','scam'=>true,'why'=>'An unexpected prize combined with a payment demand is a strong warning signal.'],
        ['id'=>'meeting','text'=>'Our project meeting is tomorrow at 10. See you at the library.','scam'=>false,'why'=>'This example contains no request for secrets, money, or a suspicious destination. Lack of signals does not authenticate a real sender.'],
        ['id'=>'host-trick','text'=>'Sign in at https://google.com@destination.example to unlock your account.','scam'=>true,'why'=>'The actual host is destination.example. Text before @ is not the destination hostname.'],
        ['id'=>'security-advice','text'=>'If a caller asks for your password, hang up and call the number in your bank app.','scam'=>false,'why'=>'This is protective advice rather than a request to share a password.'],
    ];}
}
