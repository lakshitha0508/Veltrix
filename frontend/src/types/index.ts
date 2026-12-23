export interface Project { name: string; created: number; rtl_version: number; tb_version: number }
export interface TestResult { name: string; passed: boolean }
export interface SimResult { status: string; tests: number; passed: number; failed: number; results?: TestResult[]; runtime_s?: number; stdout: string; stderr: string; message?: string }
