<?php

namespace App\Services;

use App\Models\ServiceCredential;
use Illuminate\Support\Facades\Http;

class EngineClient
{
    public function request()
    {
        $options=app(EngineEndpoint::class)->options();
        $secret=(string)config('services.engine_secret');
        if($secret==='' || $secret==='changeme-amanlink-secret')throw new \App\Services\Scan\ScanFailure('scan_service.not_configured');
        $overrides = [];
        foreach (ServiceCredential::all() as $credential) {
            $setting = config("amanlink.providers.{$credential->provider}.setting");
            if ($setting) {
                if (!$credential->enabled) {
                    $overrides[$setting] = '';
                } elseif ($credential->secret !== null && $credential->secret !== '') {
                    $overrides[$setting] = $credential->secret;
                }
            }
        }
        $request = Http::acceptJson()->connectTimeout(5)->withOptions($options)->withHeaders([
            'X-Request-ID' => request()->attributes->get('request_id', ''),
            'X-Engine-Secret' => config('services.engine_secret'),
            'X-Provider-Config' => base64_encode(json_encode((object) $overrides, JSON_THROW_ON_ERROR)),
            'X-Official-Entities' => base64_encode(json_encode(app(OfficialEntities::class)->snapshot(), JSON_THROW_ON_ERROR)),
        ]);
        if (in_array(parse_url(config('services.engine_url'), PHP_URL_HOST), ['127.0.0.1', 'localhost', '[::1]'], true)) {
            $request->withOptions(['proxy' => '']);
        }
        return $request;
    }

    public function url(string $path): string
    {
        if(!preg_match('~^(?:scan|extract|internal)/[a-z][a-z0-9/-]*$~D',$path))throw new \InvalidArgumentException('Invalid engine operation');
        return rtrim(config('services.engine_url'), '/') . '/' . ltrim($path, '/');
    }
}
