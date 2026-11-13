<?php

namespace App\Services\Scan;

use App\Services\EngineClient;
use Illuminate\Http\Client\ConnectionException;
use Illuminate\Http\Client\Response;
use Illuminate\Http\UploadedFile;

class ScanGateway
{
    public function __construct(private EngineClient $engine) {}

    public function json(string $path, array $payload, int $timeout = 30): array
    {
        return $this->decode($this->send($path, $payload, $timeout));
    }

    public function upload(string $path, string $field, UploadedFile $file, array $payload = [], int $timeout = 30): Response
    {
        return $this->send($path, $payload, $timeout, $field, $file);
    }

    public function decode(Response $response): array
    {
        $data = $response->json();
        if (!is_array($data)) throw new ScanFailure('scan_service.unreadable', 502);
        return $data;
    }

    private function send(string $path, array $payload, int $timeout, ?string $field = null, ?UploadedFile $file = null): Response
    {
        $stream = null;
        try {
            $request = $this->engine->request()->timeout($timeout);
            if ($file !== null) {
                $limit=in_array($path,['scan/file','extract/auto-probe'],true)?16*1024*1024:5*1024*1024;
                if(!$file->getSize() || $file->getSize()>$limit || strlen($file->getClientOriginalName())>255)throw new ScanFailure('security.invalid_upload',422);
                if($field==='image' && !UploadContent::image($file))throw new ScanFailure('security.invalid_image',422);
                if($path==='scan/email' && !UploadContent::email($file))throw new ScanFailure('security.invalid_upload',422);
                $stream = fopen($file->getRealPath(), 'rb');
                if ($stream === false) throw new ScanFailure('scan_service.unavailable');
                $name=preg_replace('/[\x00-\x1f\x7f]/','_',$file->getClientOriginalName());
                $request->attach($field, $stream, $name);
            }
            $response = $request->post($this->engine->url($path), $payload);
            if (!$response->successful()) {
                $key = match ($response->status()) {
                    401, 403 => 'scan_service.rejected',
                    413 => 'scan_service.too_large',
                    422 => 'scan_service.invalid_input',
                    default => 'scan_service.engine_failed',
                };
                throw new ScanFailure($key, 502);
            }
            return $response;
         } catch (ConnectionException $error) {
            $previous=$error->getPrevious();$context=$previous && method_exists($previous,'getHandlerContext')?$previous->getHandlerContext():[];
            throw new ScanFailure(($context['errno']??null)===28?'scan_service.timeout':'scan_service.offline');
        } catch (ScanFailure $error) {
            throw $error;
        } catch (\Throwable) {
            // Do not retain request bodies, headers, provider credentials or exception messages.
            throw new ScanFailure('scan_service.unavailable');
        } finally {
            if (is_resource($stream)) fclose($stream);
        }
    }
}
