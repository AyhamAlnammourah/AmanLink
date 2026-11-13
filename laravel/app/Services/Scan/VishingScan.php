<?php
namespace App\Services\Scan;
final class VishingScan
{
    public function __construct(private ScanGateway $gateway) {}
    public function scan(array $answers): ScanResultData
    {
        $asks=array_unique($answers['asks']??[]);
        if(count($asks)>1 && array_intersect($asks,['none','unknown']))throw \Illuminate\Validation\ValidationException::withMessages(['asks'=>__('product.contradictory')]);
        return new ScanResultData($this->gateway->json('scan/vishing', $answers));
    }
}
