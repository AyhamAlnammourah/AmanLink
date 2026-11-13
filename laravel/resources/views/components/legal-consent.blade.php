{{-- TODO-LEGAL-REVIEW: account acknowledgment is separate from every optional provider/case/family consent. --}}
<section class="legal-consent" aria-labelledby="legal-welcome" data-legal-consent>
 <h2 id="legal-welcome">{{ __('legal.welcome') }}</h2>
 <p>{{ __('product.control_text') }}</p>
 <p><a href="{{ route('legal.page',['page'=>'privacy','lang'=>app()->getLocale()]) }}">{{ __('legal.pages.privacy.title') }}</a> · <a href="{{ route('legal.page',['page'=>'terms','lang'=>app()->getLocale()]) }}">{{ __('legal.pages.terms.title') }}</a> · <bdi>{{ config('legal.version') }}</bdi></p>
 <form method="POST" action="{{ route('legal.accept') }}">@csrf
  <input type="hidden" name="version" value="{{ config('legal.version') }}"><input type="hidden" name="lang" value="{{ app()->getLocale() }}">
  <label class="legal-check"><input type="checkbox" name="consent" value="1" required> <span>{{ __('legal.ack') }}</span></label>
  <button class="btn btn--primary" type="submit">{{ __('legal.accept') }}</button>
 </form>
</section>
