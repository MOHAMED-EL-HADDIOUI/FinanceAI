'use client';

import { BatchUploadZone } from '@/components/batch-upload/BatchUploadZone';
import { UploadQueue } from '@/components/batch-upload/UploadQueue';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/Button';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import {
  FileText,
  Upload,
  Zap,
  CheckCircle,
  Clock,
  AlertCircle,
  ArrowLeft,
  Info,
} from 'lucide-react';
import Link from 'next/link';

export default function BatchUploadPage() {
  return (
    <div className="container mx-auto py-8 px-4 max-w-7xl">
      {/* Header */}
      <div className="mb-8">
        <div className="flex items-center gap-4 mb-4">
          <Link href="/documents">
            <Button variant="outline" size="sm">
              <ArrowLeft className="h-4 w-4 mr-2" />
              Back to Documents
            </Button>
          </Link>
        </div>
        
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-4xl font-bold mb-2">Batch Document Upload</h1>
            <p className="text-muted-foreground text-lg">
              Upload multiple documents with intelligent processing, OCR, and auto-categorization
            </p>
          </div>
          <div className="flex items-center gap-2">
            <Badge variant="secondary" className="text-sm px-3 py-1">
              <Zap className="h-4 w-4 mr-1" />
              Premier Feature
            </Badge>
          </div>
        </div>
      </div>

      {/* Features Info */}
      <Alert className="mb-8 border-blue-200 dark:border-blue-800 bg-blue-50 dark:bg-blue-950">
        <Info className="h-4 w-4 text-blue-600 dark:text-blue-400" />
        <AlertTitle className="text-blue-900 dark:text-blue-100">Smart Processing Enabled</AlertTitle>
        <AlertDescription className="text-blue-800 dark:text-blue-200">
          Your documents will be automatically processed with:
          <ul className="list-disc list-inside mt-2 space-y-1">
            <li><strong>OCR (Optical Character Recognition)</strong> - Extract text from scanned documents and images</li>
            <li><strong>Auto-categorization</strong> - AI-powered classification based on content and context</li>
            <li><strong>Table extraction</strong> - Detect and extract structured data from tables</li>
            <li><strong>Document versioning</strong> - Track changes and maintain version history</li>
          </ul>
        </AlertDescription>
      </Alert>

      {/* Stats Cards */}
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-8">
        <Card>
          <CardHeader className="pb-3">
            <CardDescription>Max Files Per Batch</CardDescription>
            <CardTitle className="text-3xl">100</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <FileText className="h-4 w-4" />
              PDF, DOCX, TXT, Images
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardDescription>Max File Size</CardDescription>
            <CardTitle className="text-3xl">50 MB</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Upload className="h-4 w-4" />
              Per File
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardDescription>Processing Speed</CardDescription>
            <CardTitle className="text-3xl">~30s</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <Clock className="h-4 w-4" />
              Avg per Document
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardHeader className="pb-3">
            <CardDescription>Success Rate</CardDescription>
            <CardTitle className="text-3xl">98%</CardTitle>
          </CardHeader>
          <CardContent>
            <div className="flex items-center gap-2 text-sm text-muted-foreground">
              <CheckCircle className="h-4 w-4" />
              OCR Accuracy
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Content */}
      <Tabs defaultValue="upload" className="space-y-6">
        <TabsList className="grid w-full max-w-md grid-cols-2">
          <TabsTrigger value="upload">
            <Upload className="h-4 w-4 mr-2" />
            Upload Files
          </TabsTrigger>
          <TabsTrigger value="queue">
            <Clock className="h-4 w-4 mr-2" />
            Processing Queue
          </TabsTrigger>
        </TabsList>

        <TabsContent value="upload" className="space-y-6">
          {/* Upload Zone */}
          <BatchUploadZone />

          {/* Usage Tips */}
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <AlertCircle className="h-5 w-5 text-blue-500" />
                Tips for Best Results
              </CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div className="space-y-2">
                  <h4 className="font-semibold flex items-center gap-2">
                    <CheckCircle className="h-4 w-4 text-green-500" />
                    Document Quality
                  </h4>
                  <ul className="text-sm text-muted-foreground space-y-1 pl-6">
                    <li>• Use high-resolution scans (300+ DPI)</li>
                    <li>• Ensure text is clear and readable</li>
                    <li>• Avoid skewed or rotated pages</li>
                    <li>• Use good lighting for photos</li>
                  </ul>
                </div>

                <div className="space-y-2">
                  <h4 className="font-semibold flex items-center gap-2">
                    <CheckCircle className="h-4 w-4 text-green-500" />
                    File Organization
                  </h4>
                  <ul className="text-sm text-muted-foreground space-y-1 pl-6">
                    <li>• Use descriptive filenames</li>
                    <li>• Group related documents</li>
                    <li>• Remove duplicate files</li>
                    <li>• Check file size before upload</li>
                  </ul>
                </div>

                <div className="space-y-2">
                  <h4 className="font-semibold flex items-center gap-2">
                    <CheckCircle className="h-4 w-4 text-green-500" />
                    Supported Formats
                  </h4>
                  <ul className="text-sm text-muted-foreground space-y-1 pl-6">
                    <li>• PDF documents (.pdf)</li>
                    <li>• Word documents (.docx)</li>
                    <li>• Text files (.txt)</li>
                    <li>• Images (.jpg, .png, .tiff)</li>
                  </ul>
                </div>

                <div className="space-y-2">
                  <h4 className="font-semibold flex items-center gap-2">
                    <CheckCircle className="h-4 w-4 text-green-500" />
                    Processing Features
                  </h4>
                  <ul className="text-sm text-muted-foreground space-y-1 pl-6">
                    <li>• Automatic OCR for scanned docs</li>
                    <li>• AI-powered categorization</li>
                    <li>• Table data extraction</li>
                    <li>• Version control & tracking</li>
                  </ul>
                </div>
              </div>
            </CardContent>
          </Card>
        </TabsContent>

        <TabsContent value="queue">
          <UploadQueue />
        </TabsContent>
      </Tabs>

      {/* Help Section */}
      <Card className="mt-8">
        <CardHeader>
          <CardTitle>Need Help?</CardTitle>
          <CardDescription>
            Common questions about batch document upload
          </CardDescription>
        </CardHeader>
        <CardContent className="space-y-4">
          <div>
            <h4 className="font-semibold mb-2">How long does processing take?</h4>
            <p className="text-sm text-muted-foreground">
              Processing time depends on file size and complexity. Simple PDFs take 10-20 seconds, 
              while scanned documents with OCR may take 30-60 seconds per file. You can monitor 
              progress in real-time in the Processing Queue tab.
            </p>
          </div>

          <div>
            <h4 className="font-semibold mb-2">What happens if processing fails?</h4>
            <p className="text-sm text-muted-foreground">
              Failed documents are marked clearly in the queue. You can retry individual files 
              or entire batches with one click. Common causes include corrupted files, unsupported 
              formats, or temporary server issues.
            </p>
          </div>

          <div>
            <h4 className="font-semibold mb-2">Can I upload while processing?</h4>
            <p className="text-sm text-muted-foreground">
              Yes! You can start new batch uploads while previous batches are still processing. 
              Our system handles multiple batches in parallel with intelligent queue management.
            </p>
          </div>

          <div>
            <h4 className="font-semibold mb-2">How accurate is the auto-categorization?</h4>
            <p className="text-sm text-muted-foreground">
              Our AI-powered categorization achieves 92%+ accuracy by analyzing document content, 
              structure, and context. You can always review and adjust categories manually after processing.
            </p>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
