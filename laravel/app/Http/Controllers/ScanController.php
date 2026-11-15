<?php

namespace App\Http\Controllers;

use App\Services\Scan\{LinkScan, FileScan, SmsScan, QrScan, DomainScan, EmailScan, BreachScan, ScanFailure, ScanResultData};
use Illuminate\Http\Request;

/** HTTP validation and presentation only. Scan services are also usable without HTTP. */
class ScanController extends Controller
{
    public function index()
    {
        $scanTypes = [
            ['id' => 'link', 'name' => 'Link / Website Scan', 'icon' => 'link', 'desc' => 'Check URLs for phishing and malicious indicators'],
            ['id' => 'file', 'name' => 'File Scan', 'icon' => 'file', 'desc' => 'Check file hashes and suspicious extensions'],
            ['id' => 'sms', 'name' => 'SMS / Message Scan', 'icon' => 'message', 'desc' => 'Detect social engineering in text messages'],
            ['id' => 'qr', 'name' => 'QR Code Scan', 'icon' => 'qr', 'desc' => 'Extract and analyze hidden QR code content'],
            ['id' => 'domain', 'name' => __('domain.title'), 'icon' => 'globe', 'desc' => __('domain.description')],
            ['id' => 'email', 'name' => __('smart.scanners.email'), 'icon' => 'mail', 'desc' => __('smart.email_card')],
            ['id' => 'breach', 'name' => 'Data Breach Check', 'icon' => 'shield', 'desc' => 'Look for your email in known data breaches'],
        ];

        return view('scan.index', compact('scanTypes'));
    }

    public function showLink() { return view('scan.link'); }
    public function showFile() { return view('scan.file'); }
    public function showSms() { return redirect()->route('message.index'); }
    public function showQr() { return view('scan.qr'); }
    public function showDomain() { return view('scan.domain'); }
    public function showEmail() { return view('scan.email'); }
    public function showBreach() { return view('scan.breach'); }

    private function present(callable $run, string $type)
    {
        try {
            /** @var ScanResultData $scan */
            $scan = $run();
            app(\App\Services\SecurityAudit::class)->record('scan.completed', 'info', ['scan_type' => $type, 'result_status' => 'completed'], request()->user()?->id);
            $data = ['result' => $scan->toArray(), 'scanType' => $type, 'casePayload' => $scan->casePayload,'feedbackPayload'=>$scan->feedbackPayload,
                'presentation' => app(\App\Services\Web\ScanPresentation::class)->make($scan->toArray(), request()->user()?->prefersExpertView() ?? false)];
            if ($type === 'sms') $data['fragments'] = $scan->fragments;
            return response()->view('scan.result', $data)
                ->header('Cache-Control', 'no-store, private');
        } catch (ScanFailure $error) {
            app(\App\Services\SecurityAudit::class)->record('scan.unavailable', 'notice', ['scan_type' => $type, 'http_status' => $error->httpStatus], request()->user()?->id);
            return response()->view('scan.result', ['error' => $error->getMessage()], $error->httpStatus)->header('Cache-Control', 'no-store, private');
        } catch (\Throwable $error) {
            app(\App\Services\SecurityAudit::class)->record('scan.failed', 'warning', ['scan_type' => $type, 'exception_class' => get_class($error)], request()->user()?->id);
            return response()->view('scan.result', ['error' => __('scan_service.unavailable')], 503)->header('Cache-Control', 'no-store, private');
        }
    }

    public function scanLink(Request $request, LinkScan $scanner)
    {
        $v = $request->validate(['url' => 'required|string|max:2000', 'consent' => 'nullable|boolean']);
        return $this->present(fn () => $scanner->scan($v['url'], (bool) ($v['consent'] ?? false), $request->user()), 'link');
    }

    public function scanFile(Request $request, FileScan $scanner)
    {
        $v = $request->validate(['file' => 'required|file|max:16384', 'consent' => 'nullable|boolean']);
        return $this->present(fn () => $scanner->scan($v['file'], (bool) ($v['consent'] ?? false), $request->user()), 'file');
    }

    public function scanSms(Request $request, SmsScan $scanner)
    {
        $v = $request->validate(['message' => 'required|string|max:5000', 'consent' => 'nullable|boolean']);
        return $this->present(fn () => $scanner->scan($v['message'], (bool) ($v['consent'] ?? false), $request->user()), 'sms');
    }

    public function scanQr(Request $request, QrScan $scanner)
    {
        $v = $request->validate(['image' => ['required','file','max:5120',new \App\Rules\SupportedImage], 'consent' => 'nullable|boolean']);
        return $this->present(fn () => $scanner->scan($v['image'], (bool) ($v['consent'] ?? false), $request->user()), 'qr');
    }

    public function scanDomain(Request $request, DomainScan $scanner)
    {
        $v = $request->validate(['domain' => 'required|string|max:255']);
        return $this->present(fn () => $scanner->scan($v['domain'], $request->user()), 'domain');
    }

    public function scanEmail(Request $request, EmailScan $scanner)
    {
        $v = $request->validate(['file' => 'required|file|max:5120', 'dns_consent' => 'nullable|boolean']);
        return $this->present(fn () => $scanner->scan($v['file'], (bool) ($v['dns_consent'] ?? false), $request->user()), 'email');
    }

    public function scanBreach(Request $request, BreachScan $scanner)
    {
        $v = $request->validate(['email' => 'required|email|max:255', 'consent' => 'nullable|boolean']);
        return $this->present(fn () => $scanner->scan($v['email'], (bool) ($v['consent'] ?? false), $request->user()), 'breach');
    }

    public function decodedQr(Request $request, QrScan $scanner)
    {
        $v = $request->validate(['payload' => 'required|string|max:8192']);
        return $this->present(fn () => $scanner->decoded($v['payload'], $request->user()), 'qr');
    }

    public function history(Request $request)
    {
        return view('scan.history', ['scans' => $request->user()->scanResults()->latest()->paginate(20)]);
    }
}
