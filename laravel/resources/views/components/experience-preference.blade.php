@props(['user', 'prompt' => false, 'id' => 'experience'])
<section class="result-section experience-choice" id="{{ $id }}" lang="{{ app()->getLocale() }}" dir="{{ app()->getLocale() === 'ar' ? 'rtl' : 'ltr' }}" @if($prompt) data-experience-question @endif>
    <h2>{{ __($prompt ? 'experience.title' : 'experience.settings') }}</h2>
    <p id="{{ $id }}-help">{{ __('experience.intro') }}</p>
    <form method="POST" action="{{ route('profile.experience') }}">
        @csrf @method('PUT')
        <fieldset aria-describedby="{{ $id }}-help"><legend>{{ __('experience.settings') }}</legend>
            <label><input type="radio" name="experience_level" value="normal" @checked(!$user->prefersExpertView())> <strong>{{ __('experience.normal') }}</strong> — {{ __('experience.normal_help') }}</label>
            <label><input type="radio" name="experience_level" value="expert" @checked($user->prefersExpertView())> <strong>{{ __('experience.expert') }}</strong> — {{ __('experience.expert_help') }}</label>
        </fieldset>
        <div class="result-actions"><button class="btn btn--primary" name="intent" value="choose">{{ __('experience.save') }}</button>
        @if($prompt)<button class="btn btn--ghost" name="intent" value="skip">{{ __('experience.skip') }}</button>@endif</div>
    </form>
    <form method="POST" action="{{ route('profile.language') }}">@csrf
        <span>{{ __('experience.language') }}</span>
        <button type="submit" class="btn btn--ghost" name="locale" value="ar" lang="ar">العربية</button>
        <button type="submit" class="btn btn--ghost" name="locale" value="en" lang="en">English</button>
    </form>
</section>
