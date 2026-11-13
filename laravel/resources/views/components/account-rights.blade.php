{{-- TODO-LEGAL-REVIEW: deletion and retention wording requires legal review. --}}
<section class="result-section"><h2>{{ __('rights.title') }}</h2><a class="btn btn--ghost" href="{{ route('account.data') }}">{{ __('rights.download_json') }} / CSV</a><p><a href="{{ route('legal.page',['page'=>'privacy','lang'=>app()->getLocale()]) }}#request-form">{{ __('rights.requests') }}</a></p></section>
<section class="result-section" aria-labelledby="account-deletion-title"><h2 id="account-deletion-title">{{ __('rights.delete') }}</h2><p>{{ __('rights.delete_note') }}</p><p>{{ __(config('amanlink.account_purge_enabled')?'rights.purge_on':'rights.purge_off') }}</p>
<form method="POST" action="{{ route('safety.delete') }}">@csrf @method('DELETE')
 <label for="delete-phrase">{{ __('rights.phrase') }}</label><input id="delete-phrase" name="phrase" type="text" autocomplete="off" required pattern="DELETE" dir="ltr">
 <label class="legal-check"><input type="checkbox" name="confirm" value="1" required><span>{{ __('rights.confirm') }}</span></label>
 <button class="btn btn--ghost" type="submit">{{ __('rights.delete_button') }}</button>
</form></section>
