<?php
namespace App\Services\Scan;
use Illuminate\Http\UploadedFile;
final class ImageScan
{
    public function __construct(private ScanGateway $gateway) {}
    public function process(UploadedFile $image, string $action): ImageData
    {
        if (!in_array($action, ['inspect', 'scrub'], true)) throw new ScanFailure('scan_service.invalid_input', 422);
        $response = $this->gateway->upload('extract/image-'.$action, 'image', $image, timeout: 45);
        return $action === 'scrub' ? new ImageData(bytes: $response->body()) : new ImageData(inspection: $this->gateway->decode($response));
    }
}
