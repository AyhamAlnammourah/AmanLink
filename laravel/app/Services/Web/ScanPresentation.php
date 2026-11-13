<?php
namespace App\Services\Web;

use App\Services\TechnicalResponse;
use App\Services\Scan\ScanRecorder;

/** Web projection only: never scans, changes verdicts or enriches API DTOs. */
final class ScanPresentation
{
    public function __construct(private ScanRecorder $metadata) {}

    public function make(array $result, bool $expert, bool $historical = false): array
    {
        $type = $result['scan_type'];
        $level = $result['threat_level'];
        $details = $result['details'];
        $statuses = [$details['analysis_status'] ?? null, $details['lookup_status'] ?? null,
            $details['inspection_status'] ?? null, $details['email_metadata']['analysis_status'] ?? null];
        $incomplete = count(array_intersect($statuses, ['inconclusive', 'unavailable', 'partial', 'consent_required'])) > 0;
        $summaryKey = $incomplete ? ($level === 'potential_threat' ? 'partial_warning' : 'incomplete') : $level;
        $title = __('experience.verdict.'.$level);
        if ($incomplete && $level !== 'potential_threat') $title = __('experience.inconclusive');
        if ($expert && $type === 'domain' && isset($details['lookup_status'])) $title = __('domain.'.($details['lookup_status'] === 'ok' ? 'available' : 'inconclusive'));
        $summary = __('experience.summary.'.$summaryKey);
        $actionKey = $incomplete && $level !== 'potential_threat' ? 'incomplete' : ($level === 'potential_threat' ? $type : 'verify');
        if (!in_array($actionKey, ['link', 'file', 'sms', 'qr', 'domain', 'email', 'breach', 'message', 'incomplete', 'verify'])) $actionKey = 'verify';
        $safe = TechnicalResponse::redact($result);
        $view = ['expert' => $expert, 'historical' => $historical, 'title' => $title,
            'fraud_advice'=>app(FraudAdvice::class)->forResult($result),
            'tone' => $incomplete && $level !== 'potential_threat' ? 'inconclusive' : $level,
            'summary' => $summary, 'action' => __('experience.action.'.$actionKey), 'type' => $type,
            'qr_previews' => [], 'signals' => [], 'sections' => [], 'json' => null, 'export_json' => null];
        if ($type === 'qr') {
            foreach ($safe['details']['codes'] ?? [$safe] as $code) {
                if (!empty($code['details']['full_url'])) $view['qr_previews'][] = $code['details']['full_url'];
                foreach ($code['details']['contact_urls'] ?? [] as $url) if (!empty($url['full_url'])) $view['qr_previews'][] = $url['full_url'];
            }
        }
        $view['reasons']=[];
        foreach($safe['evidence']??$safe['details']['evidence']??[] as $item){$reason=$item['explanation'][app()->getLocale()]??null;if(is_string($reason)&&$reason!=='')$view['reasons'][]=$reason;if(count($view['reasons'])>=3)break;}
        if (!$expert) return $view; // No raw or export payload embedded in normal HTML.
        if ($type === 'domain') $view['tone'] = 'inconclusive'; // Registration data alone is not a safety verdict.
        $findings = $safe['evidence'] ?? $safe['details']['evidence'] ?? $safe['indicators'] ?? [];
        foreach ($findings as $finding) {
            if (!is_array($finding)) continue;
            $view['signals'][] = [
                'id' => $finding['signal'] ?? $finding['id'] ?? $finding['kind'] ?? __('experience.not_returned'),
                'weight' => $finding['weight'] ?? __('experience.not_returned'),
                'source' => $finding['source'] ?? __('experience.not_returned'),
                'explanation' => $finding['explanation'][app()->getLocale()] ?? (app()->getLocale() === 'en' ? ($finding['detail'] ?? __('experience.not_returned')) : __('experience.not_returned')),
            ];
        }
        $groups = [
            'registry' => ['lookup_status', 'lookup_method', 'registered_domain', 'creation_date', 'expiration_date', 'last_changed', 'age_days', 'registrar', 'name_servers', 'status', 'dns'],
            'headers' => ['sender', 'reply_to_mailbox', 'return_path_mailbox', 'message_id', 'authentication_results', 'authentication_results_raw', 'received_chain', 'dkim_signing_domains', 'alignment'],
            'hashes' => ['sha256', 'file_size_bytes', 'detected_mime', 'detected_kind', 'archive', 'pdf', 'office'],
            'coverage' => ['external_apis_used', 'reputation', 'reputation_checks', 'decoder_status', 'decode_issues', 'analysis_status', 'lookup_status', 'email_metadata', 'gemini', 'checks', 'coverage'],
        ];
        foreach ($groups as $group => $keys) {
            $data = array_intersect_key($safe['details'], array_flip($keys));
            $view['sections'][$group] = $data ? $this->json($data) : null;
        }
        $view['fingerprint'] = $safe['analysis']['rules_sha256'] ?? null;
        $view['json'] = $this->json($safe);
        $view['export_json'] = $this->json($this->metadataExport($result, $summary));
        $view['safe_result'] = $safe;
        return $view;
    }

    public function metadataExport(array $result, ?string $summary = null): array
    {
        $type = $result['scan_type'] === 'message' ? 'sms' : $result['scan_type'];
        $snapshot = $this->metadata->snapshot($type, $result);
        $snapshot['summary'] = $summary ?? __('experience.summary.'.$result['threat_level']);
        $snapshot['analysis'] = array_intersect_key($result['analysis'] ?? [], array_flip(['rules_sha256', 'schema_version', 'engine_release', 'analyzed_at']));
        $snapshot['export_scope'] = 'metadata_only';
        return TechnicalResponse::redact($snapshot);
    }

    private function json(array $data): string
    {
        return json_encode($data, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE);
    }
}
