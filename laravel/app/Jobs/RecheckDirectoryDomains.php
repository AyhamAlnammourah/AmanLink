<?php
namespace App\Jobs;
use App\Services\Directory\DirectoryMaintenance;
final class RecheckDirectoryDomains
{
    public function handle(DirectoryMaintenance $maintenance): array { return $maintenance->run(); }
}
