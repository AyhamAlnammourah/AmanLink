<?php

namespace App\Http\Controllers;

use Illuminate\Http\Request;
use Illuminate\Support\Facades\Http;
use Illuminate\Support\Facades\Auth;
use App\Models\ScanResult;

class HomeController extends Controller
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

        return view('home', ['scanTypes' => $scanTypes]);
    }
}
