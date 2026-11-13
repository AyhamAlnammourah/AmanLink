{{-- TODO-LEGAL-REVIEW: legal destinations remain draft until reviewed. --}}
<footer class="footer legal-footer">
 <div class="footer__inner"><a class="footer__brand" href="{{ route('home') }}">AmanLink.</a><p>{{ __('legal.footer_note') }}</p></div>
 <nav class="legal-footer__links" aria-label="{{ __('legal.nav') }}">
  @foreach(\App\Services\Web\LegalDesk::PAGES as $destination)
   <a href="{{ route('legal.page',['page'=>$destination,'lang'=>app()->getLocale()==='en'?'en':'ar']) }}">{{ __('legal.pages.'.$destination.'.title') }}</a>
  @endforeach
 </nav>
</footer>
