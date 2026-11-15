<?php
namespace App\Http\Controllers;

use App\Services\Scan\{MessageScan, ScanFailure};
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;

class MessageController extends Controller
{
    public function index() { return view('message.index'); }

    public function extract(Request $request, MessageScan $scanner)
    {
        abort_if($request->user()?->is_suspended ?? false, 403);
        $v = $request->validate(['image' => ['required','file','max:5120',new \App\Rules\SupportedImage]]);
        try {
            return response()->json($scanner->extract($v['image'], $request->user())->toArray())->header('Cache-Control', 'no-store');
        } catch (ScanFailure $error) {
            return response()->json(['message' => $error->getMessage()], $error->translationKey === 'scan_service.invalid_input' ? 422 : 503)->header('Cache-Control', 'no-store');
        } catch (\Throwable) {
            return response()->json(['message' => __('scan_service.unavailable')], 503)->header('Cache-Control', 'no-store');
        }
    }

    public function analyze(Request $request, MessageScan $scanner)
    {
        $v = $request->validate(['text' => 'nullable|string|max:10000', 'source' => 'required|in:whatsapp,sms,messenger,other',
            'qr_evidence' => 'nullable|string|max:32768', 'consent' => 'nullable|boolean']);
        try {
            $scan = $scanner->scan($v['text'] ?? '', $v['source'], (bool) ($v['consent'] ?? false), $request->user(), $v['qr_evidence'] ?? null);
            return response()->view('message.result', ['result' => $scan->toArray(), 'fragments' => $scan->fragments, 'casePayload' => $scan->casePayload,'feedbackPayload'=>$scan->feedbackPayload, 'presentation' => app(\App\Services\Web\ScanPresentation::class)->make($scan->toArray(), $request->user()?->prefersExpertView() ?? false)])->header('Cache-Control', 'no-store');
        } catch (ValidationException $error) {
            throw $error;
        } catch (ScanFailure $error) {
            return response()->view('scan.result', ['error' => $error->getMessage()], 503)->header('Cache-Control', 'no-store');
        } catch (\Throwable $error) {
            app(\App\Services\SecurityAudit::class)->record('message_scan.failed', 'warning', ['exception_class' => get_class($error)], $request->user()?->id);
            return response()->view('scan.result', ['error' => __('scan_service.unavailable')], 503)->header('Cache-Control', 'no-store');
        }
    }
}
