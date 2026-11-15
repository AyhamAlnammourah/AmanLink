<?php
namespace App\Http\Controllers;

use App\Services\Scan\RedirectAnalysis;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Validator;

final class RedirectAnalysisController extends Controller
{
    public function index() { return response()->view('scan.redirects')->header('Cache-Control','no-store, private'); }

    public function analyze(Request $request, RedirectAnalysis $analyzer)
    {
        abort_if($request->user()?->is_suspended ?? false,403);
        $validator=Validator::make($request->only(['url','consent']),[
            'url'=>['required','string','max:2000','regex:~^https?://~i'], 'consent'=>'accepted',
        ], ['url.*'=>__('redirects.invalid_url'),'consent.*'=>__('redirects.consent_required')]);
        // Validation failures cannot flash submitted URLs/unknown fields into the session.
        $request->replace([]); $request->query->replace([]);
        $values=$validator->validate();
        try {
            $report=$analyzer->analyze($values['url'],true,$request->user());
            return response()->view('scan.redirects',compact('report'))->header('Cache-Control','no-store, private');
        } catch (\Throwable) {
            return response()->view('scan.redirects',['error'=>__('redirects.unavailable')],503)->header('Cache-Control','no-store, private');
        }
    }
}
