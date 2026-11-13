<?php
namespace App\Services\Scan;
use App\Models\User;
final class DomainScan extends ScanService
{
    public function scan(string $domain, ?User $actor = null): ScanResultData
    {
        return $this->complete('domain', $this->gateway->json('scan/domain', ['domain' => $domain]), $actor);
    }
}
