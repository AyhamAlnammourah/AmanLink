@props(['type', 'level'])
@if($level === 'potential_threat')
@php
$steps = match($type) {
    'breach' => ['Open the affected service using its known app or bookmarked address. Change its password to a unique one.', 'Change any reused passwords on other services and enable two-factor authentication.', 'Review active sessions, sign out unfamiliar devices, and check recovery email and phone settings.'],
    'file' => ['Do not open or run the file. Quarantine or remove it using your device security software.', 'If you already ran it, disconnect from the network and run a full security scan.', 'If you entered credentials afterward, change them from a different, trusted device.'],
    'sms', 'message', 'email' => ['Do not reply with passwords, verification codes, or payment details.', 'Verify the sender through a known phone number or the organization’s official app.', 'If you shared a code or password, secure the affected account and revoke unfamiliar sessions. If you paid, contact your bank promptly.'],
    default => ['Close the page and do not enter passwords, card details, or verification codes.', 'Open the organization’s official app or a known bookmark to verify the request.', 'If you already entered credentials, change them from a trusted device and enable two-factor authentication. Contact your bank if you shared payment details.'],
};
@endphp
<section class="result-section incident-guide"><span class="eyebrow">ماذا أفعل الآن؟</span><h2>Your next safe steps</h2><ol>@foreach($steps as $step)<li>{{ $step }}</li>@endforeach</ol><p class="field-hint">A red result is a warning, not proof of compromise. These steps help reduce risk.</p><a href="{{ route('family.index') }}">Ask someone you trust · Family Circle →</a></section>
<x-incident-checklist />
@endif
