{{-- TODO-LEGAL-REVIEW: operator must review policy contents before public release. --}}
<footer class="footer legal-footer"><div class="footer__inner"><div class="footer__identity"><a class="footer__brand" href="{{ route('home') }}">AmanLink.</a><p>{{ __('product.footer_note') }}</p></div>
<nav class="footer-columns" aria-label="{{ __('legal.nav') }}">
@foreach(['platform'=>['about','contact'],'help'=>['faq','report-fraud','accessibility'],'rights'=>['privacy','terms'],'project'=>['about-the-project','how-we-judge']] as $group=>$pages)
<section><h2>{{ __('product.'.$group) }}</h2>@foreach($pages as $destination)<a href="{{ route('legal.page',['page'=>$destination,'lang'=>app()->getLocale()]) }}">{{ __('legal.pages.'.$destination.'.title') }}</a>@endforeach
@if($group==='help')<a href="{{ route('directory.index') }}">{{ __('directory.title') }}</a>@endif
@if($group==='rights')@auth<a href="{{ route('account.data') }}">{{ __('product.data') }}</a>@endauth @endif
</section>@endforeach
</nav></div><div class="footer-bottom"><small>© {{ now('Asia/Amman')->year }} {{ __('product.copyright') }}</small><form method="POST" action="{{ route('language') }}">@csrf<button name="locale" value="{{ app()->getLocale()==='ar'?'en':'ar' }}">{{ app()->getLocale()==='ar'?'English':'العربية' }}</button></form></div></footer>
