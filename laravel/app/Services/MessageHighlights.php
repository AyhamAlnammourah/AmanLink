<?php

namespace App\Services;

class MessageHighlights
{
    public static function stages(array $evidence): array
    {
        $groups = array_fill_keys(['identity', 'pressure', 'action', 'destination'], []);
        foreach ($evidence as $item) {
            $stage = $item['stage'] ?? match($item['kind'] ?? '') {
                'identity' => 'identity', 'pressure' => 'pressure', 'destination' => 'destination', default => 'action',
            };
            if (isset($groups[$stage])) $groups[$stage][] = $item;
        }
        return $groups;
    }
    public static function fromEvidence(string $text, array $evidence): array
    {
        $intervals = [];
        foreach ($evidence as $item) {
            $start = $item['start'] ?? null; $end = $item['end'] ?? null;
            if (!is_int($start) || !is_int($end) || $start < 0 || $end <= $start || $end > mb_strlen($text)) continue;
            if (isset($item['quote']) && $item['quote'] !== mb_substr($text, $start, $end-$start)) continue;
            $intervals[] = [$start, $end];
        }
        usort($intervals, fn ($a, $b) => $a[0] <=> $b[0]);
        $merged = [];
        foreach ($intervals as [$start, $end]) {
            $last = count($merged)-1;
            if ($last >= 0 && $start <= $merged[$last][1]) $merged[$last][1] = max($end, $merged[$last][1]);
            else $merged[] = [$start, $end];
        }
        $parts = []; $cursor = 0;
        foreach ($merged as [$start, $end]) {
            if ($start > $cursor) $parts[] = ['text' => mb_substr($text, $cursor, $start-$cursor), 'marked' => false];
            $parts[] = ['text' => mb_substr($text, $start, $end-$start), 'marked' => true];
            $cursor = $end;
        }
        if ($cursor < mb_strlen($text) || !$parts) $parts[] = ['text' => mb_substr($text, $cursor), 'marked' => false];
        return $parts;
    }

    public static function fragments(string $text, array $keywords): array
    {
        $keywords = array_values(array_unique(array_filter($keywords, fn ($value) => is_string($value) && mb_strlen($value) > 0 && mb_strlen($value) <= 200)));
        usort($keywords, fn ($a, $b) => mb_strlen($b) <=> mb_strlen($a));
        if (!$keywords) return [['text' => $text, 'marked' => false]];
        $pattern = '/(' . implode('|', array_map(fn ($value) => preg_quote($value, '/'), array_slice($keywords, 0, 30))) . ')/iu';
        $parts = preg_split($pattern, $text, -1, PREG_SPLIT_DELIM_CAPTURE);
        if ($parts === false) return [['text' => $text, 'marked' => false]];
        return array_map(fn ($part, $index) => ['text' => $part, 'marked' => $index % 2 === 1], $parts, array_keys($parts));
    }
}
