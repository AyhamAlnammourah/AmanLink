@extends('layouts.app')
{{-- TODO-LEGAL-REVIEW: all policy/terms text and operator details require legal review before release. --}}
@section('title', __('legal.pages.'.$page.'.title'))
@section('content')
<article class="legal-page">
 <nav class="legal-languages" aria-label="Language / اللغة"><a href="{{ route('legal.page',['page'=>$page,'lang'=>'ar']) }}" lang="ar" dir="rtl" @if(app()->getLocale()==='ar') aria-current="true" @endif>العربية</a><a href="{{ route('legal.page',['page'=>$page,'lang'=>'en']) }}" lang="en" dir="ltr" @if(app()->getLocale()==='en') aria-current="true" @endif>English</a></nav>
 <header><h1>{{ __('legal.pages.'.$page.'.title') }}</h1><p class="legal-intro">{{ __('legal.pages.'.$page.'.intro') }}</p></header>

 @if(in_array($page,['privacy','terms']))<p>{{ __('legal.version') }}: <bdi>{{ config('legal.version') }}</bdi> · {{ __('legal.date') }}: <time datetime="{{ config('legal.published_on') }}">{{ config('legal.published_on') }}</time></p>@endif
 <nav class="legal-toc" aria-label="{{ __('product.details') }}">@foreach(__('legal.pages.'.$page.'.sections') as $section)<a href="#section-{{ $loop->index }}">{{ $section[0] }}</a>@endforeach</nav>
 @foreach(__('legal.pages.'.$page.'.sections') as $section)<section class="legal-section" id="section-{{ $loop->index }}"><h2>{{ $section[0] }}</h2><p>{{ $section[1] }}</p></section>@endforeach
 @if(in_array($page,['privacy','contact','about']) && (config('legal.controller_'.app()->getLocale()) || $contactEmail))
 <section class="legal-section"><h2>{{ __('legal.controller') }}</h2>@if(config('legal.controller_'.app()->getLocale()))<p>{{ config('legal.controller_'.app()->getLocale()) }}</p>@endif
 @if($contactEmail)<h3>{{ __('legal.contact_email') }}</h3><a href="mailto:{{ $contactEmail }}"><bdi>{{ $contactEmail }}</bdi></a>@endif</section>@endif
 @if(in_array($page,['about','about-the-project']) && $team->isNotEmpty())<section class="legal-section" data-public-team><h2>{{ __('product.team') }}</h2>@foreach($team as $member)<article class="team-row"><h3>{{ app()->getLocale()==='ar'?$member->name_ar:$member->name_en }}</h3><p>{{ app()->getLocale()==='ar'?$member->role_ar:$member->role_en }}</p>@if($member->public_email)<a href="mailto:{{ $member->public_email }}">{{ $member->public_email }}</a>@endif</article>@endforeach</section>@endif
 @if($page==='privacy')
  <section class="legal-section"><h2>{{ __('legal.provider_title') }}</h2><dl>@foreach(__('legal.providers') as $provider)<dt lang="en" dir="ltr">{{ $provider[0] }}</dt><dd>{{ $provider[1] }} <a href="{{ $provider[2] }}" rel="noreferrer">{{ __('legal.provider_link') }}</a></dd>@endforeach</dl><p>{{ __('legal.session_duration',['minutes'=>config('session.lifetime')]) }}</p></section>
  <section class="legal-section"><h2>{{ __('legal.sources') }}</h2><ul><li><a href="https://www.modee.gov.jo/EBV4.0/Root_Storage/EN/1/PDP_Law_-_English_Version-_officail_translation.pdf" rel="noreferrer">{{ __('legal.law') }}</a></li><li><a href="https://www.modee.gov.jo/EN/Pages/Personal_Data_Protection_Unit?View=2201" rel="noreferrer">{{ __('legal.authority') }}</a></li></ul></section>
  <section class="legal-section" id="changelog"><h2>{{ __('legal.changelog') }}</h2><ol>@foreach(config('legal.changelog') as $release)<li><bdi>{{ $release['version'] }}</bdi> — <time datetime="{{ $release['date'] }}">{{ $release['date'] }}</time>: {{ __($release['translation']) }}</li>@endforeach</ol></section>
 @endif
 @if($page==='report-fraud')<x-fraud-advice :advice="$advice" />@endif
 @if($page==='privacy' || $page==='contact')
  <section class="legal-section" id="request-form"><h2>{{ __('legal.form_title') }}</h2>
   @if($page==='contact' || auth()->check())
    <form method="POST" action="{{ route('legal.submit',['kind'=>$page==='privacy'?'rights':'contact']) }}">@csrf
     <input type="hidden" name="lang" value="{{ app()->getLocale() }}">
     <label for="legal-category">{{ __('legal.category') }}</label><select id="legal-category" name="category" required>
      @foreach($categories as $category)<option value="{{ $category }}">{{ __('legal.categories.'.$category) }}</option>@endforeach
     </select>
     <label class="legal-check"><input type="checkbox" name="consent" value="1" required><span>{{ __('legal.form_consent') }}</span></label>
     <button class="btn btn--primary" type="submit">{{ __('legal.submit') }}</button>
    </form>
   @else<p>{{ __('legal.signin_rights') }}</p><a href="{{ route('home') }}#sign-in">{{ __('legal.welcome') }}</a>@endif
  </section>
  @auth
   <section class="legal-section"><h2>{{ __('legal.requests') }}</h2><ul>@forelse($tickets as $ticket)<li>#{{ $ticket->id }} · {{ __('legal.categories.'.$ticket->category) }} · {{ __('legal.statuses.'.$ticket->status) }} · {{ __('legal.due') }}: <time datetime="{{ $ticket->due_at->toIso8601String() }}">{{ $ticket->due_at->timezone('Asia/Amman')->format('Y-m-d H:i') }}</time></li>@empty<li>{{ __('legal.empty') }}</li>@endforelse</ul></section>
   @if($page==='privacy')
    <p><a href="{{ route('safety.settings') }}">{{ __('legal.account_tools') }}</a></p>
    <form method="POST" action="{{ route('legal.withdraw') }}">@csrf<input type="hidden" name="lang" value="{{ app()->getLocale() }}"><label class="legal-check"><input type="checkbox" name="confirm" value="1" required><span>{{ __('legal.withdraw_confirm') }}</span></label><button class="btn btn--ghost" type="submit">{{ __('legal.withdraw') }}</button></form>
   @endif
  @endauth
 @endif
</article>
@endsection
