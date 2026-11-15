<?php
namespace App\Http\Controllers;
use App\Services\Web\ExperiencePreferences;
use Illuminate\Http\Request;
final class ExperienceController extends Controller
{
    public function language(Request $request)
    {
        $v = $request->validate(['locale' => 'required|in:ar,en'], ['locale.*' => __('experience.invalid_language')]);
        $request->session()->put('web_locale', $v['locale']);
        $previous = url()->previous();
        if (!$previous || str_contains($previous, '/alerts') || str_contains($previous, '/detect') || str_contains($previous, '/language')) {
            return redirect()->route('home');
        }
        return redirect()->to($previous);
    }

    public function update(Request $request, ExperiencePreferences $preferences)
    {
        $v = $request->validate(['intent' => 'required|in:choose,skip',
            'experience_level' => 'required_unless:intent,skip|nullable|in:normal,expert'],
            ['intent.*' => __('experience.invalid'), 'experience_level.*' => __('experience.invalid')]);
        $preferences->choose($request->user(), $v['experience_level'] ?? null, $v['intent'] === 'skip');
        return back()->with('success', __('experience.saved'));
    }
}
