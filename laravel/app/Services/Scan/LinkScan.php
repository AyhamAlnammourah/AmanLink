<?php
namespace App\Services\Scan;
use App\Models\User;
final class LinkScan extends ScanService
{
    public function scan(string $url, bool $consent = false, ?User $actor = null): ScanResultData
    {
        $this->consent($actor,'link',$consent);
        return $this->complete('link', $this->gateway->json('scan/link', ['url' => $url, 'user_consent' => $consent]), $actor,feedbackRaw:['url'=>$url]);
    }
}
