<?php

namespace App\Notifications;

use App\Models\ScanResult;
use Illuminate\Notifications\Notification;

class FamilyThreatDetected extends Notification
{
    public function __construct(private ScanResult $scan) {}
    public function via(object $notifiable): array { return ['database']; }
    public function toArray(object $notifiable): array
    {
        // Share a safety alert, never the message, destination, file, or raw response.
        return ['member_id' => $this->scan->user_id, 'member_name' => $this->scan->user->name, 'scan_type' => $this->scan->scan_type_label,
            'threat_level' => 'potential_threat', 'guidance' => 'Contact your family member through a trusted channel. Help them pause before opening links, sharing codes, or making payments.'];
    }
}
