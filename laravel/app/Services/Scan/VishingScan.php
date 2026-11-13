<?php
namespace App\Services\Scan;
final class VishingScan
{
    public function __construct(private ScanGateway $gateway) {}
    public function scan(array $answers): ScanResultData
    {
        return new ScanResultData($this->gateway->json('scan/vishing', $answers));
    }
}
