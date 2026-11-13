<?php

namespace App\Services;

use App\Models\ScanResult;

class ThreatIntelligence
{
    public function summary(): array
    {
        $timezone = config('amanlink.quota_timezone', 'Asia/Amman');
        $start = now($timezone)->startOfDay()->subDays(29);
        $days = [];
        for ($i = 0; $i < 30; $i++) $days[$start->copy()->addDays($i)->format('Y-m-d')] = 0;
        $levels = ['potential_threat' => 0, 'use_caution' => 0, 'no_warning' => 0];
        $domains = [];
        foreach (ScanResult::where('created_at', '>=', $start->copy()->utc())->where('created_at', '<=', now())->cursor() as $scan) {
            $day = $scan->created_at->timezone($timezone)->format('Y-m-d');
            if (array_key_exists($day, $days)) $days[$day]++;
            if (array_key_exists($scan->threat_level, $levels)) $levels[$scan->threat_level]++;
            if ($scan->threat_level !== 'potential_threat' || !in_array($scan->scan_type, ['link', 'domain'])) continue;
            $metadata = $scan->details;
            if (is_string($metadata)) $metadata = json_decode($metadata, true);
            $host = strtolower(rtrim((string) (is_array($metadata) ? ($metadata['host'] ?? '') : ''), '.'));
            if (strlen($host) > 253 || !preg_match('/^(?=.{1,253}$)(?:[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?\.)+[a-z]{2,63}$/D', $host)) continue;
            $domains[$host] = ($domains[$host] ?? 0) + 1;
        }
        arsort($domains);
        return ['levels' => $levels, 'daily' => $days, 'domains' => array_slice($domains, 0, 5, true),
            'timezone' => $timezone, 'generated_at' => now()->toIso8601String(), 'window' => 'Last 30 calendar days'];
    }
}
