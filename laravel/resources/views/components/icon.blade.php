@props(['name' => 'shield'])
<svg {{ $attributes->merge(['class' => 'icon']) }} width="24" height="24" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
    @switch($name)
        @case('user') <circle cx="12" cy="8" r="4"/><path d="M4 21v-2a8 8 0 0116 0v2"/> @break
        @case('link') <path d="M10 13a5 5 0 007 .2l3-3a5 5 0 00-7-7l-2 2M14 11a5 5 0 00-7-.2l-3 3a5 5 0 007 7l2-2"/> @break
        @case('file') <path d="M14 2H6a2 2 0 00-2 2v16a2 2 0 002 2h12a2 2 0 002-2V8zM14 2v6h6M8 13h8M8 17h5"/> @break
        @case('message') <path d="M21 11.5a8.4 8.4 0 01-.9 3.8 8.5 8.5 0 01-7.6 4.7 8.4 8.4 0 01-3.8-.9L3 21l1.9-5.7a8.4 8.4 0 01-.9-3.8 8.5 8.5 0 014.7-7.6 8.4 8.4 0 013.8-.9h.5a8.5 8.5 0 018 8zM8 10h8M8 14h5"/> @break
        @case('qr') <rect x="3" y="3" width="6" height="6" rx="1"/><rect x="15" y="3" width="6" height="6" rx="1"/><rect x="3" y="15" width="6" height="6" rx="1"/><path d="M15 15h3v3h3v3h-6v-3M21 15v.01"/> @break
        @case('globe') <circle cx="12" cy="12" r="9"/><ellipse cx="12" cy="12" rx="4" ry="9"/><path d="M3 12h18"/> @break
        @case('mail') <rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/> @break
        @case('bell') <path d="M18 8a6 6 0 00-12 0c0 7-3 7-3 9h18c0-2-3-2-3-9M10 21h4"/> @break
        @case('chevron-down') <path d="m6 9 6 6 6-6"/> @break
        @case('close') <path d="m6 6 12 12M18 6 6 18"/> @break
        @case('arrow') <path d="M5 12h14M13 6l6 6-6 6"/> @break
        @case('external') <path d="M14 4h6v6m0-6-9 9m7-1v6a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/> @break
        @case('copy') <rect x="8" y="8" width="12" height="12" rx="2"/><path d="M16 8V6a2 2 0 0 0-2-2H6a2 2 0 0 0-2 2v8a2 2 0 0 0 2 2h2"/> @break
        @case('upload') <path d="M12 16V4m-5 5 5-5 5 5M4 16v3a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-3"/> @break
        @case('check') <path d="M5 12l4 4L19 6"/> @break
        @case('lock') <rect x="5" y="10" width="14" height="11" rx="2"/><path d="M8 10V7a4 4 0 018 0v3M12 14v3"/> @break
        @case('search') <circle cx="10.5" cy="10.5" r="6.5"/><path d="M16 16l5 5"/> @break
        @case('history') <path d="M3 11a9 9 0 119 10M3 4v7h7M12 7v5l3 2"/> @break
        @case('grid') <rect x="3" y="3" width="7" height="7" rx="1"/><rect x="14" y="3" width="7" height="7" rx="1"/><rect x="3" y="14" width="7" height="7" rx="1"/><rect x="14" y="14" width="7" height="7" rx="1"/> @break
        @case('alert') <path d="M10.3 4a2 2 0 013.4 0l8 14a2 2 0 01-1.7 3H4a2 2 0 01-1.7-3zM12 9v4M12 17h.01"/> @break
        @case('google') <path d="M20.5 12.2c0-.6-.1-1.2-.2-1.7H12v3.3h4.8a4.3 4.3 0 01-1.8 2.8v2.2h2.9c1.7-1.6 2.6-3.8 2.6-6.6z" fill="#4285F4" stroke="none"/><path d="M12 21c2.4 0 4.4-.8 5.9-2.2L15 16.6c-.8.5-1.8.8-3 .8-2.3 0-4.3-1.6-5-3.7H4v2.3A9 9 0 0012 21z" fill="#34A853" stroke="none"/><path d="M7 13.7a5.4 5.4 0 010-3.4V8H4a9 9 0 000 8z" fill="#FBBC05" stroke="none"/><path d="M12 6.6c1.3 0 2.5.5 3.4 1.3L18 5.4A9 9 0 004 8l3 2.3c.7-2.1 2.7-3.7 5-3.7z" fill="#EA4335" stroke="none"/> @break
        @default <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10zM8.5 12l2.5 2.5 4.5-5"/>
    @endswitch
</svg>
