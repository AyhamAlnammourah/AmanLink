@props(['result', 'casePayload' => null])
<details><summary>{{ __('experience.case.title') }} <span>{{ __('experience.case.optional') }}</span></summary><p>{{ match($result['scan_type'] ?? '') { 'qr' => __('qr.privacy'), 'sms', 'message' => __('message.privacy'), 'email' => __('email.private_case'), 'breach' => __('breach.privacy'), default => __('experience.case.privacy') } }}</p>
@if($casePayload)
<form method="POST" action="{{ route('cases.store') }}">@csrf<input type="hidden" name="case_payload" value="{{ $casePayload }}"><div><label for="case-title">{{ __('experience.case.label') }}</label><input type="text" id="case-title" name="title" maxlength="120" value="{{ __('experience.case.default_title') }} · {{ now(config('amanlink.quota_timezone'))->format('Y-m-d H:i') }}" required></div><label><input type="checkbox" name="consent" value="1" required> {{ __('experience.case.consent') }}</label><button>{{ __('experience.case.save') }}</button><p>{{ __('experience.case.expiry') }}</p></form>
@else<p>{{ __('experience.case.large') }}</p>@endif
</details>
