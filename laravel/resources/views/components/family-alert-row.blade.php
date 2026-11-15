@props(['alert' => null])
<li class="family-alert-row" data-family-alert-id="{{ $alert['id'] ?? '' }}">
    <span class="icon-tile icon-tile--peach"><x-icon name="alert" /></span>
    <div class="family-alert-row__body">
        <div class="family-alert-row__heading">
            <h3><bdi data-family-alert-member>{{ $alert['member'] ?? '' }}</bdi></h3>
            <span class="family-pill family-pill--unread" data-family-alert-unread @if(!($alert['unread'] ?? false)) hidden @endif>{{ __('family.unread') }}</span>
        </div>
        <p data-family-alert-check @if(empty($alert['check'])) hidden @endif>{{ $alert['check'] ?? '' }}</p>
        <p>{{ __('family.guidance') }}</p>
    </div>
    <time dir="ltr" datetime="{{ $alert['datetime'] ?? '' }}" data-family-alert-time>{{ $alert['time'] ?? '' }}</time>
</li>
