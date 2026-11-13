<?php
namespace App\Http\Controllers;
use App\Models\LegalRequest;
use App\Services\Web\{LegalDesk, FraudAdvice};
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Auth;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rule;
final class LegalController extends Controller
{
    private function validatePrivate(Request $request, array $rules, array $messages): array
    {
        $validator=Validator::make($request->only(array_keys($rules)),$rules,$messages);
        // Validation redirects must never persist arbitrary rejected form values in a session.
        $request->replace([]);
        $request->query->replace([]);
        return $validator->validate();
    }
    private function locale(Request $request): void
    {
        // Arabic first for this public information area, without changing legacy page defaults.
        $locale=$request->input('lang', $request->session()->get('web_locale',$request->session()->get('legal_locale','ar')));
        $locale=in_array($locale,['ar','en'],true) ? $locale : 'ar';
        app()->setLocale($locale);
        $request->session()->put('legal_locale',$locale);
    }
    public function show(Request $request, string $page, FraudAdvice $advice)
    {
        abort_unless(in_array($page,LegalDesk::PAGES,true),404);
        $this->locale($request);
        return response()->view('legal.page', ['page'=>$page,
            'team'=>app(\App\Services\Web\PublicContent::class)->team(),
            'contactEmail'=>filter_var(config('legal.contact_email'), FILTER_VALIDATE_EMAIL) ?: null,
            'categories'=>$page==='privacy' ? LegalDesk::RIGHTS : LegalDesk::CONTACT,
            'tickets'=>$request->user() ? LegalRequest::where('user_id',$request->user()->id)->latest()->limit(20)->get() : collect(),
            // Generic safety guidance and verified directory channels; no scan or verdict is generated.
            'advice'=>$page==='report-fraud' ? $advice->forResult([]) : null])->header('Cache-Control','no-store, private');
    }
    public function submit(Request $request, string $kind, LegalDesk $desk)
    {
        abort_unless(in_array($kind,['contact','rights'],true),404);
        if($kind==='rights') abort_unless($request->user(),403);
        // Discard unrecognized content before validation; never flash messages/files/emails.
        $request->replace($request->only(['category','consent','lang']));
        $this->locale($request);
        $v=$this->validatePrivate($request,['category'=>['required',Rule::in($kind==='rights' ? LegalDesk::RIGHTS : LegalDesk::CONTACT)],
            'consent'=>'accepted'], ['category.*'=>__('legal.invalid'),'consent.*'=>__('legal.consent_required')]);
        $desk->submit($request->user(),$kind,$v['category'],app()->getLocale());
        return redirect()->route('legal.page',['page'=>$kind==='rights'?'privacy':'contact','lang'=>app()->getLocale()])->with('success',__('legal.received'));
    }
    public function accept(Request $request, LegalDesk $desk)
    {
        $request->replace($request->only(['consent','version','lang']));
        $this->locale($request);
        $this->validatePrivate($request,['consent'=>'accepted','version'=>['required',Rule::in([config('legal.version')])]],
            ['consent.*'=>__('legal.consent_required'),'version.*'=>__('legal.version_changed')]);
        $desk->accept($request->user());
        return redirect()->route('profile.index')->with('success',__('legal.accepted'));
    }
    public function withdraw(Request $request, LegalDesk $desk)
    {
        $this->locale($request);
        $this->validatePrivate($request,['confirm'=>'accepted'],['confirm.*'=>__('legal.consent_required')]);
        $desk->withdraw($request->user());
        Auth::logout(); $request->session()->invalidate(); $request->session()->regenerateToken();
        return redirect()->route('legal.page',['page'=>'privacy','lang'=>app()->getLocale()])->with('success',__('legal.withdrawn'));
    }
    public function inbox(Request $request)
    {
        $this->locale($request);
        return view('legal.inbox',['tickets'=>LegalRequest::with('user')->latest()->paginate(30)]);
    }
    public function update(Request $request, LegalRequest $ticket, LegalDesk $desk)
    {
        $request->replace($request->only(['status','confirm','lang']));
        $this->locale($request);
        $v=$this->validatePrivate($request,['status'=>['required',Rule::in(['pending','in_progress','completed'])], 'confirm'=>'accepted'],
            ['status.*'=>__('legal.invalid'),'confirm.*'=>__('legal.consent_required')]);
        $desk->setStatus($ticket,$v['status']);
        return redirect()->route('legal.inbox')->with('success',__('legal.updated'));
    }
}
