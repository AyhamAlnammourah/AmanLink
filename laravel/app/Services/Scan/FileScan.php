<?php
namespace App\Services\Scan;
use App\Models\User;
use Illuminate\Http\UploadedFile;
final class FileScan extends ScanService
{
    public function scan(UploadedFile $file, bool $consent = false, ?User $actor = null): ScanResultData
    {
        $this->consent($actor,'file',$consent);
        $response = $this->gateway->upload('scan/file', 'file', $file, ['user_consent' => $consent], 60);
        return $this->complete('file', $this->gateway->decode($response), $actor);
    }
}
