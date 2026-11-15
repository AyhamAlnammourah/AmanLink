<?php

namespace App\Http\Controllers;

use App\Models\ScanResult;
use App\Models\ServiceCredential;
use App\Models\User;
use App\Services\EngineDiagnostics;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\DB;

class AdminController extends Controller
{
    public function index(EngineDiagnostics $engine)
    {
        $diagnostic = $engine->inspect();
        return view('admin.index', [
            'engineDiagnostic'=>$diagnostic,
            'intelligence' => $this->cachedIntelligence(),
            'users' => User::orderByDesc('id')->paginate(15),
            'providers' => $this->providerCards($diagnostic),
            'stats' => [
                'users' => User::count(), 'scans' => ScanResult::count(),
                'threats' => ScanResult::where('threat_level', 'potential_threat')->count(),
                'today' => DB::table('scan_usages')->where('status', 'completed')->where('created_at', '>=', now(config('amanlink.quota_timezone'))->startOfDay()->utc())->count(),
            ],
            'events' => DB::table('admin_events')->orderByDesc('id')->limit(12)->get(),
        ]);
    }

    private function providerCards(array $diagnostic): array
    {
        $credentials = ServiceCredential::all()->keyBy('provider');
        $cards = [];
        foreach (config('amanlink.providers') as $provider => $definition) {
            $credential = $credentials->get($provider);
            $enabled = $credential?->enabled ?? true;
            $present = $credential?->secret ? true : ($diagnostic['providers'][$definition['setting']] ?? null);
            $cards[$provider] = [
                'label' => $definition['label'],
                'enabled' => $enabled,
                'state' => match (true) {
                    !$enabled => 'disabled',
                    $present === true => 'configured',
                    $present === false => 'missing',
                    default => 'unknown',
                },
            ];
        }
        return $cards;
    }

    public function intelligence()
    {
        return response()->json($this->cachedIntelligence())->header('Cache-Control', 'no-store, private');
    }

    private function cachedIntelligence(): array
    {
        $timezone = config('amanlink.quota_timezone');
        return \Illuminate\Support\Facades\Cache::remember('admin-intelligence-'.$timezone.'-'.now($timezone)->format('Y-m-d'), 20,
            fn () => app(\App\Services\ThreatIntelligence::class)->summary());
    }

    public function updateUser(Request $request, User $user)
    {
        $validator=\Illuminate\Support\Facades\Validator::make($request->only(['scan_credits','daily_scan_limit','is_suspended']),['scan_credits'=>'required|integer|min:0|max:1000000','daily_scan_limit'=>'required|integer|min:0|max:10000','is_suspended'=>'nullable|boolean']);
        $request->replace([]);$request->query->replace([]);$values=$validator->validate();
        $values['is_suspended'] = (bool)($values['is_suspended']??false);
        if ($user->isAdmin() && $values['is_suspended']) return back()->with('error', __('The configured administrator cannot be suspended here.'));
        DB::transaction(function () use ($user, $values, $request) {
            $user->forceFill($values)->save();
            $this->audit($request, 'user.limits_updated', (string) $user->id, $values);
        });
        return back()->with('success', __('Account limits updated.'));
    }

    public function updateProvider(Request $request, string $provider)
    {
        abort_unless(array_key_exists($provider, config('amanlink.providers')), 404);
        $validator=\Illuminate\Support\Facades\Validator::make($request->only(['secret','enabled']),['secret'=>'nullable|string|min:8|max:1024','enabled'=>'nullable|boolean']);
        $request->replace([]);$request->query->replace([]);$values=$validator->validate();
        $replaced=isset($values['secret']) && $values['secret']!=='';
        DB::transaction(function () use ($request, $provider, $values, $replaced) {
            $credential = ServiceCredential::firstOrNew(['provider' => $provider]);
            if ($replaced) $credential->secret = $values['secret'];
            $credential->enabled = (bool)($values['enabled']??false);
            $credential->updated_by = $request->user()->id;
            $credential->save();
            $this->audit($request, 'provider.updated', $provider, ['enabled' => $credential->enabled, 'key_replaced' => $replaced]);
        });
        return back()->with('success', __('Provider settings saved. They apply to the next scan; keys are never displayed.'));
    }

    private function audit(Request $request, string $action, string $target, array $metadata): void
    {
        DB::table('admin_events')->insert(['actor_id' => $request->user()->id, 'action' => $action, 'target' => $target, 'metadata' => json_encode($metadata, JSON_THROW_ON_ERROR), 'created_at' => now(), 'updated_at' => now()]);
        app(\App\Services\SecurityAudit::class)->record($action, 'notice', ['target_type' => $action === 'provider.updated' ? 'provider' : 'user'] + $metadata, $request->user()->id);
    }
}
