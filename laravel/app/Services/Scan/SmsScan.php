<?php
namespace App\Services\Scan;
use App\Models\User;
use App\Services\MessageHighlights;
final class SmsScan extends ScanService
{
    public function scan(string $message, bool $consent = false, ?User $actor = null): ScanResultData
    {
        $this->consent($actor,'sms',$consent);
        $result = $this->gateway->json('scan/sms', ['message' => $message, 'user_consent' => $consent]);
        new ScanResultData($result);
        $keywords = $result['details']['flagged_keywords'] ?? [];
        $fragments = isset($result['details']['evidence'])
            ? MessageHighlights::fromEvidence($message, $result['details']['evidence'])
            : MessageHighlights::fragments($message, is_array($keywords) ? $keywords : []);
        return $this->complete('sms', $result, $actor, ['message_length' => strlen($message),
            'entity_sectors'=>$result['details']['local_packs']['sectors'] ?? [],
            'evidence_count' => count($result['details']['evidence'] ?? []),
            'links_analyzed' => $result['details']['links_analyzed'] ?? 0], $fragments,['text'=>$message]);
    }
}
