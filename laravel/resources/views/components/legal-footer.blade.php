<footer class="site-footer">
    <div class="footer-main">
        <a class="brand footer-brand" href="{{ route('home') }}" aria-label="{{ __('interface.home_label') }}">
            <span class="brand-mark"><x-icon name="shield" /></span>
            <span class="brand-name">AmanLink</span>
        </a>
        <nav class="footer-links" aria-label="{{ __('product.platform') }}">
            <a href="{{ route('directory.index') }}">{{ __('interface.directory.title') }}</a>
            @foreach (['privacy', 'terms', 'report-fraud', 'faq', 'accessibility', 'how-we-judge', 'about-the-project', 'contact'] as $page)
                <a href="{{ route('legal.page', ['page' => $page, 'lang' => app()->getLocale()]) }}">{{ __('legal.pages.'.$page.'.title') }}</a>
            @endforeach
        </nav>
    </div>
    <div class="footer-bottom"><small>© {{ now('Asia/Amman')->year }} AmanLink</small></div>
</footer>
