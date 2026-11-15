<?php
namespace App\Services\Web;

use App\Services\DisplayTime;
use App\Services\TechnicalResponse;
use App\Services\Scan\ScanRecorder;
use Illuminate\Support\Facades\Lang;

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
        $summary = __('experience.summary.'.$summaryKey);
        $actionKey = $incomplete && $level !== 'potential_threat' ? 'incomplete' : ($level === 'potential_threat' ? $type : 'verify');
        if (!in_array($actionKey, ['link', 'file', 'sms', 'qr', 'domain', 'email', 'breach', 'message', 'incomplete', 'verify'])) $actionKey = 'verify';
        $safe = TechnicalResponse::redact($result);
        $tone = $incomplete && $level !== 'potential_threat' ? 'inconclusive' : $level;
        $registration = null;
        $fileCoverage = null;
        if ($type === 'domain') {
            $available = ($details['lookup_status'] ?? null) === 'ok';
            $title = __('domain.'.($available ? 'available' : 'inconclusive'));
            $tone = $available ? 'information' : 'inconclusive';
            $summary = $available ? __('domain.guidance') : $this->registrationReason($details, $historical);
            if ($historical && !isset($details['lookup_status'])) {
                $title = __('domain.title');
                $tone = 'information';
            }
            $actionKey = 'domain';
            $registration = $this->registration($safe['details'], $available);
        }
        if ($type === 'file') {
            $fileCoverage = $this->fileCoverage($safe['details'], $historical);
            if ($tone === 'inconclusive') {
                $reputationUnavailable = in_array($details['reputation']['status'] ?? null, ['inconclusive', 'not_found'], true);
                $title = __(($details['local_inspection_status'] ?? null) === 'ok' && $reputationUnavailable
                    ? 'file.reputation_inconclusive_title'
                    : 'file.inconclusive');
                $summary = __('file.coverage_summary');
                $actionKey = 'file';
            }
        }
        $view = ['expert' => $expert, 'historical' => $historical, 'title' => $title,
            'fraud_advice' => $type === 'domain' ? null : app(FraudAdvice::class)->forResult($result),
            'tone' => $tone, 'registration' => $registration, 'file_coverage' => $fileCoverage,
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

    private function registrationReason(array $details, bool $historical): string
    {
        if ($historical && !isset($details['lookup_status'])) {
            return __('experience.saved_only');
        }

        $reason = 'domain.reason.'.($details['lookup_reason'] ?? 'invalid_response');

        return __(Lang::has($reason) ? $reason : 'domain.reason.invalid_response');
    }

    private function registration(array $details, bool $available): array
    {
        $rows = [];
        if ($available) {
            foreach (['registered_domain', 'registrar', 'creation_date', 'expiration_date', 'last_changed',
                'age_days', 'name_servers', 'status', 'lookup_method', 'source', 'fetched_at', 'cache_hit'] as $field) {
                $value = $details[$field] ?? null;
                $display = match (true) {
                    in_array($field, ['creation_date', 'expiration_date', 'last_changed', 'fetched_at']) => DisplayTime::iso8601($value),
                    is_bool($value) => __('domain.'.($value ? 'yes' : 'no')),
                    is_array($value) => implode(', ', array_filter($value, 'is_string')),
                    is_scalar($value) => (string) $value,
                    default => null,
                };
                if ($display !== null && $display !== '') {
                    $rows[] = ['label' => __('domain.fields.'.$field), 'value' => $display];
                }
            }
        }

        return ['rows' => $rows, 'signals' => $available ? ($details['registration_signals'] ?? []) : [],
            'retry' => !$available && !empty($details['retry_after_seconds'])
                ? __('domain.retry', ['seconds' => $details['retry_after_seconds']]) : null];
    }

    private function fileCoverage(array $details, bool $historical): ?array
    {
        $localStatus = $details['local_inspection_status'] ?? $details['inspection_status'] ?? null;
        if ($localStatus === null) {
            return null;
        }

        $reputation = $details['reputation'] ?? [];
        $status = $reputation['status'] ?? ($historical ? 'unknown' : 'not_requested');
        $reason = 'file.reason.'.($reputation['reason'] ?? '');
        $notes = [];
        if (isset($details['sha256'], $details['file_size_bytes'])) {
            $notes[] = __('file.local_hash', ['bytes' => $details['file_size_bytes']]);
        }
        $mime = $details['detected_mime'] ?? null;
        if ($mime === 'application/octet-stream' && $localStatus !== 'ok') {
            $notes[] = __('file.signature_limit');
        } elseif ($mime !== null && $mime !== 'application/octet-stream') {
            $notes[] = __('file.local_format', ['mime' => $mime]);
        }

        return [
            'local' => __($localStatus === 'ok' ? 'file.ok' : 'file.inconclusive'),
            'notes' => $notes,
            'reputation' => __($status === 'inconclusive' ? 'file.reputation_unavailable' : 'file.'.$status),
            'reason' => Lang::has($reason) ? __($reason) : null,
            'retry' => !empty($reputation['retry_after_seconds'])
                ? __('file.retry', ['seconds' => $reputation['retry_after_seconds']]) : null,
        ];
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
