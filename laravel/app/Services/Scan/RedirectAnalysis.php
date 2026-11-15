<?php
namespace App\Services\Scan;

use App\Models\User;
use App\Services\TechnicalResponse;
use App\Services\Web\ConsentLedger;

/** Ephemeral observations only. Deliberately bypasses ScanRecorder and case capture. */
final class RedirectAnalysis
{
    public const REASONS = ['observed','consent_required','invalid_url','blocked_or_dns','timeout','loop','rate_limited','unsupported_response','invalid_location','hop_limit','headers_too_large','network_error','busy','worker_unavailable'];
    private const TECHNOLOGY_HEADERS = [
        'apache_http_server'=>'server','caddy'=>'server','cloudflare'=>'server','envoy'=>'server',
        'gunicorn'=>'server','iis'=>'server','kestrel'=>'server','litespeed'=>'server','nginx'=>'server','openresty'=>'server',
        'asp_net'=>'x-powered-by','express'=>'x-powered-by','next_js'=>'x-powered-by','php'=>'x-powered-by','phusion_passenger'=>'x-powered-by',
    ];

    public function __construct(private ScanGateway $gateway) {}

    public function analyze(string $url, bool $consent, User $user): array
    {
        if ($user->is_suspended || $user->trashed()) throw new \Illuminate\Auth\Access\AuthorizationException;
        if (!$consent) throw new ScanFailure('redirects.consent_required', 422);
        app(ConsentLedger::class)->record($user, 'lookup.redirects', true);
        $data = $this->gateway->json('extract/redirects', ['url'=>$url,'user_consent'=>true], timeout: 7);
        if (!in_array($data['status']??null, ['complete','inconclusive'], true)
            || !in_array($data['reason']??null, self::REASONS, true)
            || !is_array($data['hops']??null) || count($data['hops'])>6
            || ($data['body_bytes_read']??null)!==0) throw new ScanFailure('redirects.unavailable');
        $safe=['status'=>$data['status'],'reason'=>$data['reason'],'hops'=>[], 'final_registered_domain'=>$this->domain($data['final_registered_domain']??null)];
        foreach ($data['hops'] as $hop) {
            if (!is_string($hop['url']??null) || strlen($hop['url'])>8000
                || !preg_match('~^https?://~i',$hop['url']) || !is_int($hop['http_status']??null)
                || $hop['http_status']<100 || $hop['http_status']>599
                || !is_array($hop['technology_hints']??[]) || count($hop['technology_hints']??[])>10) throw new ScanFailure('redirects.unavailable');
            $hints=[];
            foreach ($hop['technology_hints']??[] as $hint) {
                if (!is_array($hint) || !is_string($hint['technology']??null)
                    || !isset(self::TECHNOLOGY_HEADERS[$hint['technology']])
                    || ($hint['source_header']??null)!==self::TECHNOLOGY_HEADERS[$hint['technology']]) throw new ScanFailure('redirects.unavailable');
                $hints[]=['technology'=>$hint['technology'],'source_header'=>$hint['source_header']];
            }
            $safe['hops'][]=['url'=>$hop['url'],'http_status'=>$hop['http_status'],'registered_domain'=>$this->domain($hop['registered_domain']??null),'technology_hints'=>$hints];
        }
        if (($safe['status']==='complete')!==($safe['reason']==='observed') || ($safe['status']==='complete' && !$safe['hops'])) throw new ScanFailure('redirects.unavailable');
        if ($safe['status']!=='complete') $safe['final_registered_domain']=null;
        return TechnicalResponse::redact($safe);
    }

    private function domain(mixed $value): ?string
    {
        if ($value===null) return null;
        if (!is_string($value) || strlen($value)>253 || !preg_match('/^[a-z0-9.-]+$/Di',$value)) throw new ScanFailure('redirects.unavailable');
        return $value;
    }
}
