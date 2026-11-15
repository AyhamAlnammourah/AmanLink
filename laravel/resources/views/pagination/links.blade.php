@if ($paginator->hasPages())
    <nav class="pagination" aria-label="{{ __('interface.pagination.label') }}">
        @if ($paginator->previousPageUrl())
            <a class="button button-secondary" href="{{ $paginator->previousPageUrl() }}" rel="prev">
                <x-icon name="arrow" class="dir-arrow pagination-back" />
                {{ __('interface.pagination.previous') }}
            </a>
        @endif
        <span class="pagination-current">
            {{ __('interface.pagination.position', ['page' => $paginator->currentPage(), 'last' => $paginator->lastPage()]) }}
        </span>
        @if ($paginator->nextPageUrl())
            <a class="button button-secondary" href="{{ $paginator->nextPageUrl() }}" rel="next">
                {{ __('interface.pagination.next') }}
                <x-icon name="arrow" class="dir-arrow" />
            </a>
        @endif
    </nav>
@endif
