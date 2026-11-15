@props(['value', 'link' => false])
<button class="button button-secondary button-small directory-copy" type="button" data-directory-copy="{{ $value }}"
        data-copied="{{ __('interface.directory.copied') }}"
        data-copy-failed="{{ __($link ? 'interaction.directory.copy_failed_link' : 'interface.directory.copy_failed') }}" hidden>
    <x-icon name="copy" />
    {{ __($link ? 'interaction.directory.copy_link' : 'interaction.directory.copy_value') }}
</button>
<span class="directory-copy-status" role="status"></span>
