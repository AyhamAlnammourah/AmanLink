<?php
namespace App\Services\Scan;
use App\Models\User;
use Illuminate\Http\UploadedFile;
final class QrScan extends ScanService
{
    public function scan(UploadedFile $image, bool $consent = false, ?User $actor = null): ScanResultData
    {
        $this->consent($actor,'qr',$consent);
        $response = $this->gateway->upload('scan/qr', 'image', $image, ['user_consent' => $consent]);
        return $this->complete('qr', $this->gateway->decode($response), $actor);
    }
    public function decoded(string $payload, ?User $actor = null): ScanResultData
    {
        return $this->complete('qr', $this->gateway->json('scan/qr-payload', ['payload' => $payload], 20), $actor);
    }
}
