<?php

namespace App\Services\Scan;

use App\Models\User;
use App\Services\MessageHighlights;
use Illuminate\Http\UploadedFile;
use Illuminate\Support\Facades\Crypt;
use Illuminate\Validation\ValidationException;

final class MessageScan extends ScanService
{
    public function extract(UploadedFile $image, User $actor): PayloadData
    {
        $response = $this->gateway->upload('extract/message', 'image', $image, timeout: 65);
        $data = $this->gateway->decode($response);
        $urls = array_values(array_filter($data['qr_urls'] ?? [], static fn ($url) => is_string($url) && strlen($url) <= 2000));
        $data['qr_evidence'] = ($urls || !empty($data['qr_coverage_limited'])) ? Crypt::encryptString(json_encode([
            'user_id' => $actor->id, 'expires_at' => now()->addMinutes(30)->timestamp,
            'urls' => array_slice($urls, 0, 5), 'coverage_limited' => (bool) ($data['qr_coverage_limited'] ?? false),
        ], JSON_THROW_ON_ERROR)) : null;
        return new PayloadData($data);
    }

    public function scan(string $text, string $source, bool $consent = false, ?User $actor = null, ?string $qrEvidence = null, bool $persist = true): ScanResultData
    {
        $urls = [];
        $limited = false;
        if ($qrEvidence !== null && $qrEvidence !== '') {
            try {
                $capture = json_decode(Crypt::decryptString($qrEvidence), true, 512, JSON_THROW_ON_ERROR);
                if ($actor === null || ($capture['user_id'] ?? null) !== $actor->id
                    || ($capture['expires_at'] ?? 0) < now()->timestamp || !is_array($capture['urls'] ?? null)) {
                    throw new \RuntimeException();
                }
                $urls = array_slice($capture['urls'], 0, 5);
                $limited = (bool) ($capture['coverage_limited'] ?? false);
            } catch (\Throwable) {
                throw ValidationException::withMessages(['text' => __('scan_service.evidence_expired')]);
            }
        }
        if (!trim($text) && !$urls) throw ValidationException::withMessages(['text' => __('scan_service.message_required')]);
        $this->consent($actor,'message',$consent);
        $result = $this->gateway->json('scan/message', ['text' => $text, 'source' => $source, 'qr_urls' => $urls,
            'qr_coverage_limited' => $limited, 'user_consent' => $consent]);
        new ScanResultData($result);
        if (!is_array($result['details']['evidence'] ?? null)) throw new ScanFailure('scan_service.unreadable', 502);
        return $this->complete('sms', $result, $persist ? $actor : null, [
            'analysis_mode' => 'message_lab', 'source' => $source, 'evidence_count' => count($result['details']['evidence']),
            'entity_sectors'=>$result['details']['local_packs']['sectors'] ?? [],
            'links_analyzed' => $result['details']['links_analyzed'] ?? 0,
            'qr_comparison' => $result['details']['qr_comparison']['status'] ?? 'not_present',
        ], MessageHighlights::fromEvidence($text, $result['details']['evidence']),['text'=>$text]);
    }
}
