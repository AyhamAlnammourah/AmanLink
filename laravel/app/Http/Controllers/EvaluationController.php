<?php

namespace App\Http\Controllers;

use App\Models\EvaluationRun;
use App\Services\EngineClient;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\ValidationException;

class EvaluationController extends Controller
{
    public function index()
    {
        return view('evaluation.index', ['runs' => EvaluationRun::latest()->paginate(10)]);
    }

    public function template()
    {
        $path = database_path('fixtures/evaluation-demo.csv');
        abort_unless(is_file($path), 503);
        $contents = file_get_contents($path);
        abort_if($contents === false, 503);
        return response($contents, 200, ['Content-Type' => 'text/csv; charset=UTF-8',
            'Content-Disposition' => 'attachment; filename="amanlink-synthetic-demo.csv"', 'Cache-Control' => 'no-store, private']);
    }

    public function messageDataset()
    {
        $path = base_path('../engine/tests/data/messages_synthetic.csv');
        abort_unless(is_file($path), 503);
        $contents = file_get_contents($path);
        abort_if($contents === false, 503);
        return response($contents, 200, ['Content-Type' => 'text/csv; charset=UTF-8',
            'Content-Disposition' => 'attachment; filename="amanlink-synthetic-messages-120.csv"', 'Cache-Control' => 'no-store, private']);
    }

    public function messageBenchmark(Request $request, EngineClient $engine)
    {
        $request->validate(['consent' => 'accepted']);
        if (EvaluationRun::count() >= 100) return back()->with('error', __('message.benchmark_full'));
        try {
            $response = $engine->request()->timeout(120)->post($engine->url('internal/evaluate/messages-benchmark'));
            $report = $response->json();
            if (!$response->successful() || ($report['format'] ?? '') !== 'amanlink-evaluation-v1'
                || ($report['sample_count'] ?? 0) !== 120) throw new \RuntimeException('Benchmark unavailable');
            $run = EvaluationRun::create(['user_id' => $request->user()->id, 'name' => __('message.benchmark_title'), 'report' => $report]);
            return redirect()->route('evaluation.show', $run->id);
        } catch (\Throwable $error) {
            return back()->with('error', __('message.benchmark_unavailable'));
        }
    }

    public function run(Request $request, EngineClient $engine)
    {
        $values = $request->validate(['name' => 'required|string|max:120', 'source' => 'required|string|min:5|max:1000',
            'dataset' => 'required|file|max:1024', 'consent' => 'accepted']);
        $file = fopen($values['dataset']->getRealPath(), 'rb');
        try {
            $header = fgetcsv($file, 0, ',', '"', '');
            if (is_array($header)) $header[0] = preg_replace('/^\xEF\xBB\xBF/', '', $header[0]);
            if ($header !== ['id', 'text', 'label', 'origin']) throw ValidationException::withMessages(['dataset' => 'CSV columns must be exactly: id,text,label,origin (UTF-8, comma-separated).']);
            $samples = [];
            while (($row = fgetcsv($file, 0, ',', '"', '')) !== false) {
                if ($row === [null]) continue;
                if (count($samples) >= 500 || count($row) !== 4) throw ValidationException::withMessages(['dataset' => 'Use 2–500 records with exactly four columns per record.']);
                $sample = array_combine($header, $row);
                $validator = Validator::make($sample, ['id' => ['required', 'string', 'regex:/^[A-Za-z0-9_-]{1,64}$/D'], 'text' => 'required|string|max:5000',
                    'label' => 'required|in:phishing,benign', 'origin' => 'required|in:synthetic,real']);
                if ($validator->fails() || !mb_check_encoding($sample['text'], 'UTF-8')) throw ValidationException::withMessages(['dataset' => 'Invalid fields in data record '.(count($samples) + 1).'. Use non-personal IDs, UTF-8 text, phishing/benign labels, and synthetic/real origins.']);
                $samples[] = $sample;
            }
            if (count($samples) < 2) throw ValidationException::withMessages(['dataset' => 'Provide at least two labeled messages.']);
        } finally { fclose($file); }
        if (EvaluationRun::count() >= 100) throw ValidationException::withMessages(['dataset' => 'The evaluation archive is full (100 runs). Delete an old run first.']);
        try {
            $response = $engine->request()->timeout(120)->post($engine->url('internal/evaluate'), ['name' => $values['name'], 'source' => $values['source'], 'samples' => $samples]);
        } catch (\Throwable $error) {
            return back()->with('error', 'The local evaluation engine is unavailable. Start the engine and retry.');
        }
        if ($response->status() === 422) {
            $detail = $response->json('detail');
            throw ValidationException::withMessages(['dataset' => is_string($detail) ? $detail : 'The engine rejected this dataset. Check its size, IDs, and labels.']);
        }
        $report = $response->json();
        if (!$response->successful() || !is_array($report) || ($report['format'] ?? '') !== 'amanlink-evaluation-v1'
            || !is_array($report['variants'] ?? null)) return back()->with('error', 'Evaluation did not return a valid report. No run was saved.');
        $run = EvaluationRun::create(['user_id' => $request->user()->id, 'name' => $values['name'], 'report' => $report]);
        return redirect()->route('evaluation.show', $run->id);
    }

    public function show(int $run)
    {
        $item = EvaluationRun::findOrFail($run);
        if(($item->report['format']??'')==='amanlink-evaluation-v2')return view('evaluation.v2',['run'=>$item,'report'=>$item->report]);
        return view('evaluation.show', ['run' => $item, 'report' => $item->report]);
    }

    public function download(int $run)
    {
        $report = EvaluationRun::findOrFail($run)->report;
        return response()->streamDownload(fn () => print(json_encode($report, JSON_PRETTY_PRINT | JSON_UNESCAPED_UNICODE | JSON_UNESCAPED_SLASHES | JSON_INVALID_UTF8_SUBSTITUTE)),
            'amanlink-evaluation-'.$run.'.json', ['Content-Type' => 'application/json', 'Cache-Control' => 'no-store, private']);
    }

    public function destroy(Request $request, int $run)
    {
        $request->validate(['confirm' => 'accepted']);
        EvaluationRun::findOrFail($run)->delete();
        return redirect()->route('evaluation.index')->with('success', 'Evaluation report deleted.');
    }
}
