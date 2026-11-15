<?php
namespace App\Http\Controllers;

use App\Services\Scan\{ImageScan, ScanFailure};
use Illuminate\Http\Request;

class ImagePrivacyController extends Controller
{
    public function index() { return view('privacy.image'); }
    public function process(Request $request, ImageScan $scanner)
    {
        abort_if($request->user()?->is_suspended ?? false, 403);
        $v = $request->validate(['image' => ['required','file','max:5120',new \App\Rules\SupportedImage], 'action' => 'required|in:inspect,scrub']);
        try {
            $image = $scanner->process($v['image'], $v['action']);
            if ($v['action'] === 'scrub') return response($image->bytes)->withHeaders(['Content-Type' => 'image/png',
                'Content-Disposition' => 'attachment; filename="amanlink-clean.png"', 'Cache-Control' => 'no-store, private', 'X-Content-Type-Options' => 'nosniff']);
            return response()->view('privacy.image', ['inspection' => $image->inspection])->header('Cache-Control', 'no-store, private');
        } catch (ScanFailure $error) { return back()->with('error', $error->getMessage()); }
        catch (\Throwable) { return back()->with('error', __('scan_service.unavailable')); }
    }
}
