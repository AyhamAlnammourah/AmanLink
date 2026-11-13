<?php
namespace App\Services\Scan;
use App\Models\User;
use Illuminate\Http\UploadedFile;
final class EmailScan extends ScanService
{
    public function scan(UploadedFile $file, bool $dnsConsent = false, ?User $actor = null): ScanResultData
    {
        $this->consent($actor,'email',$dnsConsent);
        $response = $this->gateway->upload('scan/email', 'file', $file, ['dns_consent' => $dnsConsent ? '1' : '0']);
        return $this->complete('email', $this->gateway->decode($response), $actor);
    }
}
