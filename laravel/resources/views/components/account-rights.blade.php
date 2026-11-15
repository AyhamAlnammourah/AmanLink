@props(['showExport' => true])
{{-- TODO-LEGAL-REVIEW: deletion and retention wording requires legal review. --}}
<section>
    <h2>{{ $showExport ? __('rights.title') : __('rights.requests') }}</h2>
    <div class="action-row">
        @if($showExport)
            <a class="text-link" href="{{ route('account.data') }}">{{ __('interface.profile.export') }}</a>
        @endif
        <a class="text-link" href="{{ route('legal.page', ['page' => 'privacy', 'lang' => app()->getLocale()]) }}#request-form">{{ __('rights.requests') }}</a>
    </div>
</section>
<section aria-labelledby="account-deletion-title">
    <h2 id="account-deletion-title">{{ __('rights.delete') }}</h2>
    <p>{{ __('rights.delete_note') }}</p>
    <p>{{ __(config('amanlink.account_purge_enabled') ? 'rights.purge_on' : 'rights.purge_off') }}</p>
    <form method="POST" action="{{ route('safety.delete') }}">
        @csrf
        @method('DELETE')
        <label for="delete-phrase">{{ __('rights.phrase') }}</label>
        <input id="delete-phrase" name="phrase" type="text" autocomplete="off" required pattern="DELETE" dir="ltr">
        <label class="consent-label"><input type="checkbox" name="confirm" value="1" required><span>{{ __('rights.confirm') }}</span></label>
        <button class="button button-secondary button-danger" type="submit">{{ __('rights.delete_button') }}</button>
    </form>
</section>
