<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Model;

class ScanResult extends Model
{
    protected static function booted(): void
    {
        static::created(function (self $scan) {
            app(\App\Services\FamilyAlerts::class)->send($scan);
        });
    }

    protected $table = 'scan_results';

    protected $fillable = [
        'user_id', 'scan_type', 'threat_level', 'summary', 'details',
    ];

    protected $casts = [
        'details' => 'array',
        'created_at' => 'datetime',
        'updated_at' => 'datetime',
    ];

    public function user()
    {
        return $this->belongsTo(User::class);
    }

    /**
     * Get the CSS class for the threat level badge.
     */
    public function getThreatColorAttribute(): string
    {
        return match ($this->threat_level) {
            'potential_threat' => 'red',
            'use_caution' => 'yellow',
            'no_warning' => 'green',
            default => 'gray',
        };
    }

    /**
     * Get human-readable threat level label.
     */
    public function getThreatLabelAttribute(): string
    {
        return match ($this->threat_level) {
            'potential_threat' => 'Potential Threat',
            'use_caution' => 'Use Caution',
            'no_warning' => 'No Warning Signs',
            default => 'Unknown',
        };
    }

    /**
     * Get human-readable scan type label.
     */
    public function getScanTypeLabelAttribute(): string
    {
        if(is_array($this->details)&&($this->details['analysis_mode']??null)==='universal')return __('smart.title');
        if ($this->scan_type === 'sms') {
            $metadata = $this->details;
            if (is_string($metadata)) $metadata = json_decode($metadata, true);
            if (is_array($metadata) && ($metadata['analysis_mode'] ?? null) === 'message_lab') return 'Message Lab';
        }
        return match ($this->scan_type) {
            'link' => 'Link / Website',
            'file' => 'File Scan',
            'sms' => 'SMS / Message',
            'qr' => 'QR Code',
            'domain' => __('domain.title'),
            'email' => 'Email Header',
            'breach' => 'Data Breach Check',
            default => ucfirst($this->scan_type),
        };
    }
}
