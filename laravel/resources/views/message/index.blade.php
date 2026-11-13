@extends('layouts.app')
@section('title', 'Message lab')
@section('content')
<div class="workspace-header"><div><span class="eyebrow">A SECOND LOOK AT THE WHOLE MESSAGE</span><h1>From a screenshot to the signals.</h1><p>WhatsApp, SMS, Messenger, or any message. Bring the text or a screenshot.</p></div><span class="workspace-badge"><x-icon name="lock" /> Local Arabic & English OCR</span></div>
<div class="message-lab">
<section class="message-input-panel">
    <div class="message-steps"><span>01 · Bring the message</span><span>02 · Review the text</span><span>03 · Follow the evidence</span></div>
    <div class="screenshot-panel"><h2>Start with a screenshot</h2><p>PNG, JPEG, or WebP · up to 5 MB. Extraction runs on this server and does not use an external API.</p>
        <label for="screenshot" class="screenshot-picker"><x-icon name="file" /><span>Choose a screenshot</span><input id="screenshot" type="file" accept="image/png,image/jpeg,image/webp" data-extract-url="{{ route('message.extract') }}"></label>
        <button type="button" id="extract-screenshot" class="btn btn--ghost btn--sm" disabled>Extract text locally</button>
        <img class="screenshot-preview" id="screenshot-preview" alt="Your selected message screenshot" hidden>
        <p id="ocr-status" class="field-hint" role="status" aria-live="polite">You can also skip the image and paste text below.</p>
        <div id="qr-extraction" class="qr-extraction" hidden><strong>QR links decoded from this screenshot</strong><ul id="qr-extraction-links"></ul><p>These destinations will be compared with the links in your reviewed text. Links are not opened.</p></div>
    </div>
    <form action="{{ route('message.analyze') }}" method="POST" class="scan-form message-form">@csrf
        <input type="hidden" name="qr_evidence" id="qr-evidence" value="">
        <div class="form-group"><label for="source">Message source <span class="field-hint">For context only</span></label><select id="source" name="source">@foreach(['whatsapp' => 'WhatsApp', 'sms' => 'SMS', 'messenger' => 'Messenger', 'other' => 'Another source'] as $value => $label)<option value="{{ $value }}" @selected(old('source', 'other') === $value)>{{ $label }}</option>@endforeach</select></div>
        <div class="form-group"><label for="message-text">Review or paste the message</label><textarea id="message-text" name="text" rows="8" dir="auto" maxlength="10000" required placeholder="Paste a message here, or extract text from a screenshot above…">{{ old('text') }}</textarea><p class="field-hint">Correct OCR mistakes before you analyze, especially URLs, digits, and verification codes.</p></div>
        <label class="consent-label"><input type="checkbox" name="consent" value="1"> {{ __('message.consent') }}</label>
        <button class="btn btn--primary btn--lg btn--block" type="submit">Analyze the evidence <x-icon name="arrow" /></button>
        <p class="field-hint">One completed analysis uses one scan credit. Uploads and message text are not saved in your history.</p>
    </form>
</section>
<aside class="message-context"><span class="eyebrow">WHAT WE LOOK FOR</span><h2>A message is more than a link.</h2><div><x-icon name="message" /><h3>The request</h3><p>Pressure, payment requests, prizes, and requests to share a verification code or password.</p></div><div><x-icon name="link" /><h3>The destination</h3><p>The visible hostname and registered domain, checked together with the wording.</p></div><div><x-icon name="shield" /><h3>The combination</h3><p>A payment request paired with a flagged destination can mean more than either signal alone.</p></div><p class="info-note">A screenshot cannot prove who sent a message or reveal a hidden clickable URL. Results describe observed evidence, not a guarantee of authenticity.</p></aside>
</div>
@endsection
