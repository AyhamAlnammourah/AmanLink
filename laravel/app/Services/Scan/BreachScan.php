<?php
namespace App\Services\Scan;
use App\Models\User;
final class BreachScan extends ScanService
{
    public function scan(string $email, bool $consent = false, ?User $actor = null): ScanResultData
    {
        $this->consent($actor,'breach',$consent);
        return $this->complete('breach', $this->gateway->json('scan/breach', ['email' => $email, 'user_consent' => $consent]), $actor);
    }
}
