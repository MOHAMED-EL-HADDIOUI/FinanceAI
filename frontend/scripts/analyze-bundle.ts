#!/usr/bin/env node
// Bundle Analyzer - Analyze webpack bundle size and composition

import fs from 'fs';
import path from 'path';
import { gzipSync } from 'zlib';

interface BundleStats {
  name: string;
  size: number;
  gzipSize: number;
  percentage: number;
}

interface BundleAnalysis {
  totalSize: number;
  totalGzipSize: number;
  bundles: BundleStats[];
  largestBundles: BundleStats[];
  recommendations: string[];
}

const SIZE_THRESHOLDS = {
  vendor: 250 * 1024,      // 250KB
  app: 150 * 1024,         // 150KB
  route: 50 * 1024,        // 50KB per route
  total: 500 * 1024        // 500KB total
};

async function analyzeBundles(buildDir: string): Promise<BundleAnalysis> {
  console.log('[Bundle Analyzer] Analyzing bundles...\n');
  
  const bundles: BundleStats[] = [];
  let totalSize = 0;
  let totalGzipSize = 0;
  
  // Read all JS files from build directory
  const files = fs.readdirSync(buildDir)
    .filter(file => file.endsWith('.js'))
    .map(file => path.join(buildDir, file));
  
  for (const file of files) {
    const content = fs.readFileSync(file);
    const size = content.length;
    const gzipSize = gzipSync(content).length;
    
    totalSize += size;
    totalGzipSize += gzipSize;
    
    bundles.push({
      name: path.basename(file),
      size,
      gzipSize,
      percentage: 0 // Will be calculated after total is known
    });
  }
  
  // Calculate percentages
  bundles.forEach(bundle => {
    bundle.percentage = (bundle.gzipSize / totalGzipSize) * 100;
  });
  
  // Sort by gzip size (largest first)
  bundles.sort((a, b) => b.gzipSize - a.gzipSize);
  
  const largestBundles = bundles.slice(0, 5);
  const recommendations = generateRecommendations(bundles, totalGzipSize);
  
  return {
    totalSize,
    totalGzipSize,
    bundles,
    largestBundles,
    recommendations
  };
}

function generateRecommendations(bundles: BundleStats[], totalGzipSize: number): string[] {
  const recommendations: string[] = [];
  
  // Check total size
  if (totalGzipSize > SIZE_THRESHOLDS.total) {
    recommendations.push(
      `⚠️ Total bundle size (${formatBytes(totalGzipSize)}) exceeds threshold (${formatBytes(SIZE_THRESHOLDS.total)})`
    );
  }
  
  // Check vendor bundle
  const vendorBundle = bundles.find(b => b.name.includes('vendor'));
  if (vendorBundle && vendorBundle.gzipSize > SIZE_THRESHOLDS.vendor) {
    recommendations.push(
      `⚠️ Vendor bundle (${formatBytes(vendorBundle.gzipSize)}) exceeds threshold (${formatBytes(SIZE_THRESHOLDS.vendor)}). Consider:
      - Tree-shaking unused exports
      - Replacing large dependencies with lighter alternatives
      - Dynamic imports for non-critical dependencies`
    );
  }
  
  // Check app bundle
  const appBundle = bundles.find(b => b.name.includes('app') || b.name.includes('main'));
  if (appBundle && appBundle.gzipSize > SIZE_THRESHOLDS.app) {
    recommendations.push(
      `⚠️ App bundle (${formatBytes(appBundle.gzipSize)}) exceeds threshold (${formatBytes(SIZE_THRESHOLDS.app)}). Consider:
      - Code splitting by route
      - Lazy loading components
      - Removing unused code`
    );
  }
  
  // Check route bundles
  const routeBundles = bundles.filter(b => 
    !b.name.includes('vendor') && 
    !b.name.includes('app') && 
    !b.name.includes('main') &&
    !b.name.includes('runtime')
  );
  
  const largeRoutes = routeBundles.filter(b => b.gzipSize > SIZE_THRESHOLDS.route);
  if (largeRoutes.length > 0) {
    recommendations.push(
      `⚠️ ${largeRoutes.length} route bundle(s) exceed threshold (${formatBytes(SIZE_THRESHOLDS.route)}):
      ${largeRoutes.map(b => `  - ${b.name}: ${formatBytes(b.gzipSize)}`).join('\n      ')}`
    );
  }
  
  // Check for duplicate dependencies
  const duplicateSuggestion = checkDuplicates(bundles);
  if (duplicateSuggestion) {
    recommendations.push(duplicateSuggestion);
  }
  
  if (recommendations.length === 0) {
    recommendations.push('✅ All bundles are within size thresholds!');
  }
  
  return recommendations;
}

function checkDuplicates(bundles: BundleStats[]): string | null {
  // Simple heuristic: if we have multiple small bundles with similar names,
  // they might contain duplicate code
  const smallBundles = bundles.filter(b => b.gzipSize < 10 * 1024 && b.gzipSize > 1 * 1024);
  
  if (smallBundles.length > 10) {
    return `ℹ️ ${smallBundles.length} small bundles detected. Consider:
      - Configuring webpack's splitChunks optimization
      - Creating a common chunk for shared dependencies
      - Analyzing with webpack-bundle-analyzer for duplicates`;
  }
  
  return null;
}

function formatBytes(bytes: number): string {
  if (bytes === 0) return '0 B';
  
  const k = 1024;
  const sizes = ['B', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return `${(bytes / Math.pow(k, i)).toFixed(2)} ${sizes[i]}`;
}

function printAnalysis(analysis: BundleAnalysis): void {
  console.log('═══════════════════════════════════════════════════════════');
  console.log('                    BUNDLE ANALYSIS                        ');
  console.log('═══════════════════════════════════════════════════════════\n');
  
  console.log(`📦 Total Size:       ${formatBytes(analysis.totalSize)}`);
  console.log(`🗜️  Gzipped Size:     ${formatBytes(analysis.totalGzipSize)}`);
  console.log(`📊 Compression:      ${((1 - analysis.totalGzipSize / analysis.totalSize) * 100).toFixed(1)}%`);
  console.log(`📁 Bundle Count:     ${analysis.bundles.length}\n`);
  
  console.log('───────────────────────────────────────────────────────────');
  console.log('Top 5 Largest Bundles (Gzipped)');
  console.log('───────────────────────────────────────────────────────────\n');
  
  analysis.largestBundles.forEach((bundle, index) => {
    console.log(`${index + 1}. ${bundle.name}`);
    console.log(`   Size:       ${formatBytes(bundle.size)}`);
    console.log(`   Gzipped:    ${formatBytes(bundle.gzipSize)}`);
    console.log(`   Percentage: ${bundle.percentage.toFixed(1)}%\n`);
  });
  
  console.log('───────────────────────────────────────────────────────────');
  console.log('Recommendations');
  console.log('───────────────────────────────────────────────────────────\n');
  
  analysis.recommendations.forEach(rec => {
    console.log(rec + '\n');
  });
  
  console.log('═══════════════════════════════════════════════════════════\n');
}

// Main execution
async function main() {
  const buildDir = process.argv[2] || path.join(process.cwd(), 'build', 'static', 'js');
  
  if (!fs.existsSync(buildDir)) {
    console.error(`❌ Build directory not found: ${buildDir}`);
    console.error('Run "npm run build" first, then run this analyzer.');
    process.exit(1);
  }
  
  try {
    const analysis = await analyzeBundles(buildDir);
    printAnalysis(analysis);
    
    // Exit with error code if recommendations found (except success message)
    const hasIssues = analysis.recommendations.some(r => r.startsWith('⚠️'));
    process.exit(hasIssues ? 1 : 0);
    
  } catch (error) {
    console.error('❌ Analysis failed:', error);
    process.exit(1);
  }
}

main();
