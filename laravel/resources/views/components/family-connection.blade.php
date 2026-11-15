@props(['link', 'incoming' => false])
@php
    $state = $link->status === 'pending' && $link->expires_at->isPast() ? 'expired' : $link->status;
    $person = $incoming ? $link->member : $link->guardian;
    $email = $incoming ? $person?->email : $link->guardian_email;
@endphp
<li class="family-connection">
    <div class="family-connection__heading">
        <strong><bdi>{{ $person?->name ?? $email ?? __('family.unavailable_member') }}</bdi></strong>
        <span class="family-pill family-pill--{{ $state }}">{{ __('family.'.$state) }}</span>
    </div>
    @if($person && $email)<bdi dir="ltr" class="field-hint">{{ $email }}</bdi>@endif
    @if($state === 'pending')
        <small>{{ __('family.expires_on', ['date' => $link->expires_at->timezone(config('amanlink.quota_timezone', 'Asia/Amman'))->format('Y-m-d H:i')]) }}</small>
        <p>{{ __($incoming ? 'family.accept_permission' : 'family.pending_note') }}</p>
    @endif
    <div class="family-connection__actions">
        @if($incoming && $state === 'pending' && $person)
            <form method="POST" action="{{ route('family.accept', $link->id) }}">
                @csrf
                <input type="hidden" name="consent" value="1">
                <button class="button button-small button-primary" type="submit">{{ __('family.accept') }}</button>
            </form>
        @endif
        @if(!$incoming && in_array($state, ['revoked', 'expired'], true))
            <form method="POST" action="{{ route('family.invite') }}">
                @csrf
                <input type="hidden" name="email" value="{{ $link->guardian_email }}">
                <input type="hidden" name="consent" value="1">
                <button class="button button-small button-secondary" type="submit">{{ __('family.reinvite') }}</button>
            </form>
        @elseif($state !== 'expired')
            <form method="POST" action="{{ route('family.revoke', $link->id) }}">
                @csrf
                @method('DELETE')
                <button class="button button-small button-secondary" type="submit">
                    {{ __($incoming && $state === 'pending' ? 'family.decline' : 'family.disconnect') }}
                </button>
            </form>
        @endif
    </div>
</li>
