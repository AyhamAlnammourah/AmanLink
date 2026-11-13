@props(['user', 'large' => false])
<span {{ $attributes->class(['user-avatar', 'user-avatar--large' => $large]) }} aria-hidden="true">
    <span>{{ mb_strtoupper(mb_substr(trim($user->name), 0, 1)) }}</span>
    @if($user->google_avatar_url)
        <img src="{{ $user->google_avatar_url }}" alt="" referrerpolicy="no-referrer" data-google-avatar>
    @endif
</span>
