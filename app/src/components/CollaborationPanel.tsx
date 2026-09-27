import { useEffect, useState } from 'react';
import { tripsAPI } from '@/services/api';
import type {
  Collaborator,
  CollaborationComment,
  CollaborationCommentRequest,
  CollaborationExpenseRequest,
  SharedExpense,
} from '@/types';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Textarea } from '@/components/ui/textarea';
import { Card, CardContent, CardHeader, CardTitle } from '@/components/ui/card';
import { Loader2, MessageSquare, CreditCard, Users } from 'lucide-react';
import toast from 'react-hot-toast';

interface CollaborationPanelProps {
  tripId: string;
}

export function CollaborationPanel({ tripId }: CollaborationPanelProps) {
  const [collaborators, setCollaborators] = useState<Collaborator[]>([]);
  const [comments, setComments] = useState<CollaborationComment[]>([]);
  const [expenses, setExpenses] = useState<SharedExpense[]>([]);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'viewer' | 'editor'>('viewer');
  const [commentMessage, setCommentMessage] = useState('');
  const [expenseDescription, setExpenseDescription] = useState('');
  const [expenseAmount, setExpenseAmount] = useState('');
  const [expenseSplitWith, setExpenseSplitWith] = useState('');
  const [loading, setLoading] = useState(true);
  const [isInviting, setIsInviting] = useState(false);
  const [isCommenting, setIsCommenting] = useState(false);
  const [isAddingExpense, setIsAddingExpense] = useState(false);

  useEffect(() => {
    void loadCollaborationData();
  }, [tripId]);

  const loadCollaborationData = async () => {
    setLoading(true);
    try {
      const [collabs, commentsData, expensesData] = await Promise.all([
        tripsAPI.getCollaborators(tripId),
        tripsAPI.getComments(tripId),
        tripsAPI.getExpenses(tripId),
      ]);
      setCollaborators(collabs);
      setComments(commentsData);
      setExpenses(expensesData);
    } catch (err) {
      toast.error('Failed to load collaboration data');
    } finally {
      setLoading(false);
    }
  };

  const handleInvite = async () => {
    if (!inviteEmail.trim()) return;
    setIsInviting(true);
    try {
      await tripsAPI.inviteCollaborator(tripId, {
        email: inviteEmail,
        role: inviteRole,
      });
      setInviteEmail('');
      toast.success('Collaborator invited!');
      await loadCollaborationData();
    } catch (err) {
      toast.error('Failed to invite collaborator');
    } finally {
      setIsInviting(false);
    }
  };

  const handleCommentSubmit = async () => {
    if (!commentMessage.trim()) return;
    setIsCommenting(true);
    const payload: CollaborationCommentRequest = {
      message: commentMessage,
    };
    try {
      await tripsAPI.addComment(tripId, payload);
      setCommentMessage('');
      toast.success('Comment added!');
      await loadCollaborationData();
    } catch {
      toast.error('Failed to add comment');
    } finally {
      setIsCommenting(false);
    }
  };

  const handleExpenseSubmit = async () => {
    if (!expenseDescription.trim() || !expenseAmount.trim()) return;
    setIsAddingExpense(true);
    const splitIds = expenseSplitWith
      .split(',')
      .map((value) => Number(value.trim()))
      .filter((id) => !Number.isNaN(id));

    const payload: CollaborationExpenseRequest = {
      description: expenseDescription,
      amount: Number(expenseAmount),
      split_with: splitIds,
    };

    try {
      await tripsAPI.addExpense(tripId, payload);
      setExpenseDescription('');
      setExpenseAmount('');
      setExpenseSplitWith('');
      toast.success('Expense recorded!');
      await loadCollaborationData();
    } catch {
      toast.error('Failed to add expense');
    } finally {
      setIsAddingExpense(false);
    }
  };

  if (loading) {
    return (
      <Card>
        <CardContent className="flex items-center justify-center py-16">
          <Loader2 className="h-6 w-6 animate-spin text-teal-600" />
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Users className="h-5 w-5 text-teal-600" />
            Collaboration
          </CardTitle>
        </CardHeader>
        <CardContent className="grid gap-6 md:grid-cols-2">
          <div className="space-y-4">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Invite a collaborator</h3>
              <p className="text-sm text-slate-500">Grant view or edit access to another account.</p>
            </div>
            <div className="space-y-3">
              <Input
                placeholder="Collaborator email"
                value={inviteEmail}
                onChange={(event) => setInviteEmail(event.target.value)}
              />
              <div className="flex gap-2">
                <button
                  type="button"
                  className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${inviteRole === 'viewer' ? 'bg-teal-600 text-white' : 'bg-slate-100 text-slate-700'}`}
                  onClick={() => setInviteRole('viewer')}
                >
                  Viewer
                </button>
                <button
                  type="button"
                  className={`rounded-xl px-4 py-2 text-sm font-semibold transition ${inviteRole === 'editor' ? 'bg-teal-600 text-white' : 'bg-slate-100 text-slate-700'}`}
                  onClick={() => setInviteRole('editor')}
                >
                  Editor
                </button>
              </div>
              <Button onClick={handleInvite} disabled={isInviting} className="w-full rounded-xl">
                {isInviting ? 'Inviting...' : 'Invite Collaborator'}
              </Button>
            </div>
          </div>

          <div className="space-y-4">
            <h3 className="text-sm font-semibold text-slate-900">Current collaborators</h3>
            {collaborators.length === 0 ? (
              <p className="text-sm text-slate-500">No collaborators yet. Invite someone to collaborate.</p>
            ) : (
              <div className="space-y-3">
                {collaborators.map((collaborator) => (
                  <div key={collaborator.id} className="rounded-2xl border border-slate-200 bg-slate-50 p-3">
                    <div className="flex items-center justify-between gap-3">
                      <div>
                        <p className="font-semibold text-slate-900">{collaborator.email}</p>
                        <p className="text-xs text-slate-500">{collaborator.role} • {collaborator.is_active ? 'Active' : 'Inactive'}</p>
                      </div>
                      <span className="rounded-full bg-teal-100 px-3 py-1 text-xs font-semibold text-teal-700">
                        {collaborator.role}
                      </span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <MessageSquare className="h-5 w-5 text-cyan-600" />
            Comments
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="space-y-3">
            <Textarea
              placeholder="Add a comment to your trip or itinerary"
              value={commentMessage}
              onChange={(event) => setCommentMessage(event.target.value)}
            />
            <Button onClick={handleCommentSubmit} disabled={isCommenting} className="rounded-xl">
              {isCommenting ? 'Posting...' : 'Post Comment'}
            </Button>
          </div>

          <div className="space-y-3">
            {comments.length === 0 ? (
              <p className="text-sm text-slate-500">No comments yet. Start the discussion with your team.</p>
            ) : (
              comments.map((comment) => (
                <div key={comment.id} className="rounded-2xl border border-slate-200 p-4">
                  <p className="text-sm font-semibold text-slate-900">{comment.user_email}</p>
                  <p className="mt-2 text-sm text-slate-700">{comment.message}</p>
                  <p className="mt-2 text-xs text-slate-500">{new Date(comment.created_at).toLocaleString()}</p>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>

      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <CreditCard className="h-5 w-5 text-amber-600" />
            Shared Expenses
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 md:grid-cols-2">
            <Input
              placeholder="Expense description"
              value={expenseDescription}
              onChange={(event) => setExpenseDescription(event.target.value)}
            />
            <Input
              placeholder="Amount"
              type="number"
              value={expenseAmount}
              onChange={(event) => setExpenseAmount(event.target.value)}
            />
          </div>
          <Input
            placeholder="Split with user IDs, comma separated"
            value={expenseSplitWith}
            onChange={(event) => setExpenseSplitWith(event.target.value)}
          />
          <Button onClick={handleExpenseSubmit} disabled={isAddingExpense} className="rounded-xl">
            {isAddingExpense ? 'Saving...' : 'Record Expense'}
          </Button>

          <div className="space-y-3">
            {expenses.length === 0 ? (
              <p className="text-sm text-slate-500">No expenses recorded yet.</p>
            ) : (
              expenses.map((expense) => (
                <div key={expense.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex items-center justify-between gap-3">
                    <p className="font-semibold text-slate-900">{expense.description}</p>
                    <span className="rounded-full bg-slate-100 px-2 py-1 text-xs text-slate-700">₹{expense.amount}</span>
                  </div>
                  <p className="text-sm text-slate-600">
                    Paid by {expense.paid_by_user_email || 'Unknown'} • Split between {expense.split_with.length + 1} people
                  </p>
                  <p className="text-xs text-slate-500">Share: ₹{expense.per_person_share.toFixed(2)}</p>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
