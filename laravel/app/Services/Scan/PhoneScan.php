<?php
namespace App\Services\Scan;
use App\Models\CommunityReport;
final class PhoneScan
{
    public function __construct(private ScanGateway $gateway) {}
    public function scan(string $phone): PayloadData
    {
        $result = $this->gateway->json('scan/phone', ['phone' => $phone], 15);
        if (!is_string($result['normalized'] ?? null)) throw new ScanFailure('scan_service.unreadable', 502);
        $hash = hash_hmac('sha256', strtolower(trim($result['normalized'])), config('app.key'));
        $count = CommunityReport::where('category', 'phone')->where('status', 'approved')->where('target_hash', $hash)->count();
        return new PayloadData(['result' => $result, 'reports' => $count]);
    }
}
