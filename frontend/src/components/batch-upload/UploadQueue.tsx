'use client';

import { useEffect, useState } from 'react';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/Card';
import { Badge } from '@/components/ui/badge';
import { Button } from '@/components/ui/Button';
import { Progress } from '@/components/ui/progress';
import { ScrollArea } from '@/components/ui/scroll-area';
import {
  Table,
  TableBody,
  TableCell,
  TableHead,
  TableHeader,
  TableRow,
} from '@/components/ui/table';
import {
  CheckCircle2,
  XCircle,
  Clock,
  AlertCircle,
  RefreshCw,
  Trash2,
  Eye,
  Loader2,
} from 'lucide-react';

interface BatchItem {
  id: string;
  batch_id: string;
  filename: string;
  file_size: number;
  status: 'pending' | 'processing' | 'completed' | 'failed';
  progress: number;
  error_message?: string;
  document_id?: string;
  created_at: string;
  started_at?: string;
  completed_at?: string;
}

interface Batch {
  id: string;
  status: 'pending' | 'processing' | 'completed' | 'failed' | 'partial';
  total_files: number;
  completed_files: number;
  failed_files: number;
  progress_percentage: number;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  items: BatchItem[];
}

const statusConfig = {
  pending: { icon: Clock, color: 'text-yellow-500', bg: 'bg-yellow-50 dark:bg-yellow-950', label: 'Pending' },
  processing: { icon: Loader2, color: 'text-blue-500', bg: 'bg-blue-50 dark:bg-blue-950', label: 'Processing' },
  completed: { icon: CheckCircle2, color: 'text-green-500', bg: 'bg-green-50 dark:bg-green-950', label: 'Completed' },
  failed: { icon: XCircle, color: 'text-red-500', bg: 'bg-red-50 dark:bg-red-950', label: 'Failed' },
  partial: { icon: AlertCircle, color: 'text-orange-500', bg: 'bg-orange-50 dark:bg-orange-950', label: 'Partial' },
};

function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  return Math.round((bytes / Math.pow(k, i)) * 100) / 100 + ' ' + sizes[i];
}

function formatDuration(startDate?: string, endDate?: string): string {
  if (!startDate) return '-';
  const start = new Date(startDate);
  const end = endDate ? new Date(endDate) : new Date();
  const seconds = Math.floor((end.getTime() - start.getTime()) / 1000);
  
  if (seconds < 60) return `${seconds}s`;
  if (seconds < 3600) return `${Math.floor(seconds / 60)}m ${seconds % 60}s`;
  return `${Math.floor(seconds / 3600)}h ${Math.floor((seconds % 3600) / 60)}m`;
}

export function UploadQueue() {
  const [batches, setBatches] = useState<Batch[]>([]);
  const [loading, setLoading] = useState(true);
  const [expandedBatch, setExpandedBatch] = useState<string | null>(null);
  const [autoRefresh, setAutoRefresh] = useState(true);

  useEffect(() => {
    fetchRecentBatches();
    
    let interval: NodeJS.Timeout;
    if (autoRefresh) {
      interval = setInterval(fetchRecentBatches, 3000); // Poll every 3 seconds
    }
    
    return () => {
      if (interval) clearInterval(interval);
    };
  }, [autoRefresh]);

  const fetchRecentBatches = async () => {
    try {
      const response = await fetch('/api/batch-upload/recent?limit=10');
      if (response.ok) {
        const data = await response.json();
        setBatches(data);
      }
    } catch (error) {
      console.error('Failed to fetch batches:', error);
    } finally {
      setLoading(false);
    }
  };

  const retryBatch = async (batchId: string) => {
    try {
      const response = await fetch(`/api/batch-upload/${batchId}/retry`, {
        method: 'POST',
      });
      if (response.ok) {
        fetchRecentBatches();
      }
    } catch (error) {
      console.error('Failed to retry batch:', error);
    }
  };

  const deleteBatch = async (batchId: string) => {
    if (!confirm('Are you sure you want to delete this batch?')) return;
    
    try {
      const response = await fetch(`/api/batch-upload/${batchId}`, {
        method: 'DELETE',
      });
      if (response.ok) {
        fetchRecentBatches();
      }
    } catch (error) {
      console.error('Failed to delete batch:', error);
    }
  };

  const toggleBatchExpansion = (batchId: string) => {
    setExpandedBatch(expandedBatch === batchId ? null : batchId);
  };

  if (loading) {
    return (
      <Card>
        <CardHeader>
          <CardTitle>Processing Queue</CardTitle>
        </CardHeader>
        <CardContent className="flex justify-center py-8">
          <Loader2 className="h-8 w-8 animate-spin text-muted-foreground" />
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader>
        <div className="flex items-center justify-between">
          <div>
            <CardTitle>Processing Queue</CardTitle>
            <CardDescription>
              Monitor batch upload progress and retry failed uploads
            </CardDescription>
          </div>
          <div className="flex items-center gap-2">
            <Button
              variant={autoRefresh ? 'default' : 'outline'}
              size="sm"
              onClick={() => setAutoRefresh(!autoRefresh)}
            >
              <RefreshCw className={`h-4 w-4 mr-2 ${autoRefresh ? 'animate-spin' : ''}`} />
              {autoRefresh ? 'Auto-refresh On' : 'Auto-refresh Off'}
            </Button>
            <Button variant="outline" size="sm" onClick={fetchRecentBatches}>
              <RefreshCw className="h-4 w-4 mr-2" />
              Refresh Now
            </Button>
          </div>
        </div>
      </CardHeader>
      <CardContent>
        {batches.length === 0 ? (
          <div className="text-center py-8 text-muted-foreground">
            No batch uploads found. Upload documents to see them here.
          </div>
        ) : (
          <ScrollArea className="h-[600px]">
            <div className="space-y-4">
              {batches.map((batch) => {
                const StatusIcon = statusConfig[batch.status].icon;
                const isExpanded = expandedBatch === batch.id;
                const hasActiveTasks = batch.status === 'processing' || batch.status === 'pending';

                return (
                  <Card key={batch.id} className={hasActiveTasks ? 'border-blue-200 dark:border-blue-800' : ''}>
                    <CardHeader className="pb-3">
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <div className="flex items-center gap-3 mb-2">
                            <Badge className={statusConfig[batch.status].bg}>
                              <StatusIcon className={`h-4 w-4 mr-1 ${statusConfig[batch.status].color} ${batch.status === 'processing' ? 'animate-spin' : ''}`} />
                              {statusConfig[batch.status].label}
                            </Badge>
                            <span className="text-sm text-muted-foreground">
                              Batch #{batch.id.slice(0, 8)}
                            </span>
                            <span className="text-sm text-muted-foreground">
                              {new Date(batch.created_at).toLocaleString()}
                            </span>
                          </div>
                          
                          <div className="flex items-center gap-4 text-sm mb-3">
                            <span>
                              <strong>{batch.total_files}</strong> files
                            </span>
                            <span className="text-green-600 dark:text-green-400">
                              <strong>{batch.completed_files}</strong> completed
                            </span>
                            {batch.failed_files > 0 && (
                              <span className="text-red-600 dark:text-red-400">
                                <strong>{batch.failed_files}</strong> failed
                              </span>
                            )}
                            {batch.started_at && (
                              <span className="text-muted-foreground">
                                Duration: {formatDuration(batch.started_at, batch.completed_at)}
                              </span>
                            )}
                          </div>

                          <div className="space-y-1">
                            <div className="flex items-center justify-between text-sm">
                              <span className="text-muted-foreground">Overall Progress</span>
                              <span className="font-medium">{batch.progress_percentage}%</span>
                            </div>
                            <Progress value={batch.progress_percentage} className="h-2" />
                          </div>
                        </div>

                        <div className="flex items-center gap-2 ml-4">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => toggleBatchExpansion(batch.id)}
                          >
                            <Eye className="h-4 w-4 mr-1" />
                            {isExpanded ? 'Hide' : 'View'} Files
                          </Button>
                          
                          {(batch.status === 'failed' || batch.status === 'partial') && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => retryBatch(batch.id)}
                            >
                              <RefreshCw className="h-4 w-4 mr-1" />
                              Retry Failed
                            </Button>
                          )}
                          
                          {batch.status === 'completed' && (
                            <Button
                              variant="ghost"
                              size="sm"
                              onClick={() => deleteBatch(batch.id)}
                            >
                              <Trash2 className="h-4 w-4 text-red-500" />
                            </Button>
                          )}
                        </div>
                      </div>
                    </CardHeader>

                    {isExpanded && batch.items && (
                      <CardContent className="pt-0">
                        <Table>
                          <TableHeader>
                            <TableRow>
                              <TableHead>Filename</TableHead>
                              <TableHead>Size</TableHead>
                              <TableHead>Status</TableHead>
                              <TableHead>Progress</TableHead>
                              <TableHead>Details</TableHead>
                            </TableRow>
                          </TableHeader>
                          <TableBody>
                            {batch.items.map((item) => {
                              const ItemIcon = statusConfig[item.status].icon;
                              return (
                                <TableRow key={item.id}>
                                  <TableCell className="font-medium">{item.filename}</TableCell>
                                  <TableCell>{formatFileSize(item.file_size)}</TableCell>
                                  <TableCell>
                                    <Badge variant="outline" className={statusConfig[item.status].bg}>
                                      <ItemIcon className={`h-3 w-3 mr-1 ${statusConfig[item.status].color} ${item.status === 'processing' ? 'animate-spin' : ''}`} />
                                      {statusConfig[item.status].label}
                                    </Badge>
                                  </TableCell>
                                  <TableCell>
                                    <div className="flex items-center gap-2">
                                      <Progress value={item.progress} className="h-1 w-20" />
                                      <span className="text-xs text-muted-foreground">{item.progress}%</span>
                                    </div>
                                  </TableCell>
                                  <TableCell>
                                    {item.error_message && (
                                      <span className="text-xs text-red-500">{item.error_message}</span>
                                    )}
                                    {item.document_id && (
                                      <Button
                                        variant="link"
                                        size="sm"
                                        className="h-auto p-0 text-xs"
                                        onClick={() => window.location.href = `/documents/${item.document_id}`}
                                      >
                                        View Document
                                      </Button>
                                    )}
                                    {item.completed_at && (
                                      <span className="text-xs text-muted-foreground">
                                        {formatDuration(item.started_at, item.completed_at)}
                                      </span>
                                    )}
                                  </TableCell>
                                </TableRow>
                              );
                            })}
                          </TableBody>
                        </Table>
                      </CardContent>
                    )}
                  </Card>
                );
              })}
            </div>
          </ScrollArea>
        )}
      </CardContent>
    </Card>
  );
}
