import { useCallback, useEffect, useMemo, useState } from 'react';
import { useAuth } from '@/context/AuthContext';
import { tripsAPI } from '@/services/api';
import { formatDateTime } from '@/services/date-format';
import { formatCurrency } from '@/services/destination-currency';
import type {
  ActivitySuggestion,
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
import { Activity, CreditCard, Loader2, MessageSquare, ThumbsDown, ThumbsUp, Users, Wifi, WifiOff } from 'lucide-react';
import toast from 'react-hot-toast';

interface CollaborationPanelProps {
  tripId: string;
  tripBudget: number;
  currencyCode: string;
  days: Array<{ id?: number; day_number: number; title: string }>;
}

export function CollaborationPanel({ tripId, tripBudget, currencyCode, days }: CollaborationPanelProps) {
  const { token, user } = useAuth();
  const [collaborators, setCollaborators] = useState<Collaborator[]>([]);
  const [comments, setComments] = useState<CollaborationComment[]>([]);
  const [expenses, setExpenses] = useState<SharedExpense[]>([]);
  const [activitySuggestions, setActivitySuggestions] = useState<ActivitySuggestion[]>([]);
  const [inviteEmail, setInviteEmail] = useState('');
  const [inviteRole, setInviteRole] = useState<'viewer' | 'editor'>('viewer');
  const [commentMessage, setCommentMessage] = useState('');
  const [expenseDescription, setExpenseDescription] = useState('');
  const [expenseAmount, setExpenseAmount] = useState('');
  const [expenseSplitWith, setExpenseSplitWith] = useState<number[]>([]);
  const [suggestionDayId, setSuggestionDayId] = useState('');
  const [suggestionTitle, setSuggestionTitle] = useState('');
  const [suggestionDescription, setSuggestionDescription] = useState('');
  const [suggestionCost, setSuggestionCost] = useState('0');
  const [suggestionType, setSuggestionType] = useState('sightseeing');
  const [loading, setLoading] = useState(true);
  const [isInviting, setIsInviting] = useState(false);
  const [isCommenting, setIsCommenting] = useState(false);
  const [isAddingExpense, setIsAddingExpense] = useState(false);
  const [isSuggesting, setIsSuggesting] = useState(false);
  const [isLive, setIsLive] = useState(false);
  const [onlineCount, setOnlineCount] = useState(0);

  const expenseTotal = useMemo(
    () => expenses.reduce((total, expense) => total + expense.amount, 0),
    [expenses],
  );
  const budgetUsage = tripBudget > 0 ? Math.min(100, (expenseTotal / tripBudget) * 100) : 0;
  const budgetRemaining = tripBudget - expenseTotal;
  const expenseBalances = useMemo(() => {
    const balances = new Map<number, number>();
    const names = new Map<number, string>();
    const currentUserId = Number(user?.id);

    if (Number.isFinite(currentUserId) && currentUserId > 0) {
      names.set(currentUserId, 'You');
    }
    collaborators.forEach((collaborator) => {
      names.set(collaborator.user_id, collaborator.user_id === currentUserId ? 'You' : collaborator.email);
    });

    expenses.forEach((expense) => {
      const participants = [...new Set(
        [expense.paid_by_user_id, ...expense.split_with].filter(
          (id): id is number => typeof id === 'number',
        ),
      )];
      if (participants.length === 0) return;

      const share = expense.amount / participants.length;
      if (typeof expense.paid_by_user_id === 'number') {
        balances.set(
          expense.paid_by_user_id,
          (balances.get(expense.paid_by_user_id) ?? 0) + expense.amount,
        );
      }
      participants.forEach((participantId) => {
        balances.set(participantId, (balances.get(participantId) ?? 0) - share);
      });
    });

    return [...balances.entries()]
      .filter(([, balance]) => Math.abs(balance) >= 0.01)
      .map(([userId, balance]) => ({
        userId,
        name: names.get(userId) ?? `Traveler ${userId}`,
        balance,
      }))
      .sort((left, right) => right.balance - left.balance);
  }, [collaborators, expenses, user?.id]);

  const expenseParticipants = collaborators.filter(
    (collaborator) => collaborator.is_active && collaborator.user_id !== Number(user?.id),
  );

  const loadCollaborationData = useCallback(async () => {
    setLoading(true);
    try {
      const [collabs, commentsData, expensesData, suggestionsData] = await Promise.all([
        tripsAPI.getCollaborators(tripId),
        tripsAPI.getComments(tripId),
        tripsAPI.getExpenses(tripId),
        tripsAPI.getActivitySuggestions(tripId),
      ]);
      setCollaborators(collabs);
      setComments(commentsData);
      setExpenses(expensesData);
      setActivitySuggestions(suggestionsData);
    } catch (err) {
      toast.error('Failed to load collaboration data');
    } finally {
      setLoading(false);
    }
  }, [tripId]);

  useEffect(() => {
    void loadCollaborationData();
  }, [loadCollaborationData]);

  useEffect(() => {
    let disposed = false;
    let socket: WebSocket | null = null;
    let reconnectTimer: number | undefined;

    const connect = () => {
      if (disposed || !token) return;

      const apiUrl = import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000/api';
      const wsProtocol = apiUrl.startsWith('https') ? 'wss:' : 'ws:';
      const apiOrigin = apiUrl.replace(/^https?:/, '').replace(/\/api\/?$/, '');
      const url = `${wsProtocol}${apiOrigin}/api/trips/${tripId}/collaboration?token=${encodeURIComponent(token)}`;
      socket = new WebSocket(url);

      socket.onopen = () => setIsLive(true);
      socket.onmessage = (event) => {
        let message: { type?: string; data?: any; online?: number; error?: string };
        try {
          message = JSON.parse(event.data);
        } catch (error) {
          console.error('Unable to parse collaboration update', error);
          return;
        }

        if (message.type === 'connected' || message.type === 'presence.updated') {
          setOnlineCount(message.online ?? 0);
        } else if (message.type === 'comment.created' && message.data) {
          setComments((current) =>
            current.some((item) => item.id === message.data.id)
              ? current
              : [...current, message.data].sort(
                  (left, right) => new Date(left.created_at).getTime() - new Date(right.created_at).getTime(),
                ),
          );
        } else if (message.type === 'expense.created' && message.data) {
          setExpenses((current) =>
            current.some((item) => item.id === message.data.id)
              ? current
              : [...current, message.data].sort(
                  (left, right) => new Date(left.created_at).getTime() - new Date(right.created_at).getTime(),
                ),
          );
        } else if (message.type === 'activity_suggestion.created' && message.data) {
          setActivitySuggestions((current) =>
            current.some((item) => item.id === message.data.id)
              ? current
              : [...current, message.data].sort(
                  (left, right) => new Date(left.created_at).getTime() - new Date(right.created_at).getTime(),
                ),
          );
        } else if (message.type === 'activity_vote.updated') {
          void tripsAPI.getActivitySuggestions(tripId).then(setActivitySuggestions).catch(() => {
            toast.error('Could not refresh activity votes');
          });
        } else if (message.type === 'collaborator.updated') {
          void tripsAPI.getCollaborators(tripId).then(setCollaborators).catch(() => {
            toast.error('Could not refresh collaborator access');
          });
        } else if (message.type === 'error') {
          console.error('Collaboration connection rejected', message.error);
        }
      };
      socket.onclose = () => {
        setIsLive(false);
        if (!disposed) reconnectTimer = window.setTimeout(connect, 3000);
      };
      socket.onerror = () => socket?.close();
    };

    connect();
    return () => {
      disposed = true;
      if (reconnectTimer !== undefined) window.clearTimeout(reconnectTimer);
      socket?.close();
    };
  }, [tripId, token]);

  useEffect(() => {
    if (!suggestionDayId && days[0]?.id !== undefined) {
      setSuggestionDayId(String(days[0].id));
    }
  }, [days, suggestionDayId]);

  useEffect(() => {
    setExpenseSplitWith(expenseParticipants.map((collaborator) => collaborator.user_id));
  }, [collaborators, user?.id]);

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
    const amount = Number(expenseAmount);
    if (!expenseDescription.trim() || !Number.isInteger(amount) || amount < 1) {
      toast.error('Enter a description and a whole-rupee amount greater than zero');
      return;
    }
    setIsAddingExpense(true);

    const payload: CollaborationExpenseRequest = {
      description: expenseDescription.trim(),
      amount,
      split_with: expenseSplitWith,
    };

    try {
      const createdExpense = await tripsAPI.addExpense(tripId, payload);
      setExpenses((current) =>
        current.some((item) => item.id === createdExpense.id)
          ? current
          : [...current, createdExpense].sort(
              (left, right) => new Date(left.created_at).getTime() - new Date(right.created_at).getTime(),
            ),
      );
      setExpenseDescription('');
      setExpenseAmount('');
      toast.success('Expense recorded!');
    } catch {
      toast.error('Failed to add expense');
    } finally {
      setIsAddingExpense(false);
    }
  };

  const handleSuggestionSubmit = async () => {
    if (!suggestionTitle.trim() || !suggestionDescription.trim() || !suggestionDayId) return;
    setIsSuggesting(true);
    try {
      const suggestion = await tripsAPI.addActivitySuggestion(tripId, {
        activity_title: suggestionTitle.trim(),
        description: suggestionDescription.trim(),
        estimated_cost: Number(suggestionCost) || 0,
        activity_type: suggestionType,
        itinerary_day_id: Number(suggestionDayId),
      });
      setActivitySuggestions((current) =>
        current.some((item) => item.id === suggestion.id) ? current : [...current, suggestion],
      );
      setSuggestionTitle('');
      setSuggestionDescription('');
      setSuggestionCost('0');
      toast.success('Activity suggested to your trip group');
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to suggest activity');
    } finally {
      setIsSuggesting(false);
    }
  };

  const handleVote = async (suggestionId: number, voteValue: -1 | 1) => {
    try {
      await tripsAPI.voteOnActivitySuggestion(tripId, suggestionId, voteValue);
      const updated = await tripsAPI.getActivitySuggestions(tripId);
      setActivitySuggestions(updated);
    } catch (error) {
      toast.error(error instanceof Error ? error.message : 'Failed to vote on activity');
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
            <span className={`ml-auto inline-flex items-center gap-1.5 rounded-full px-2.5 py-1 text-xs font-medium ${isLive ? 'bg-emerald-50 text-emerald-700' : 'bg-slate-100 text-slate-500'}`}>
              {isLive ? <Wifi className="h-3.5 w-3.5" /> : <WifiOff className="h-3.5 w-3.5" />}
              {isLive ? `Live · ${onlineCount} online` : 'Reconnecting'}
            </span>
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
            <Activity className="h-5 w-5 text-violet-600" />
            Group activity ideas
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          {days.filter((day) => day.id !== undefined).length > 0 ? (
            <div className="grid gap-3 md:grid-cols-2">
              <select
                aria-label="Itinerary day for activity"
                value={suggestionDayId}
                onChange={(event) => setSuggestionDayId(event.target.value)}
                className="h-10 rounded-md border border-slate-200 bg-white px-3 text-sm"
              >
                {days.filter((day) => day.id !== undefined).map((day) => (
                  <option key={day.id} value={day.id}>
                    Day {day.day_number}: {day.title}
                  </option>
                ))}
              </select>
              <select
                aria-label="Activity category"
                value={suggestionType}
                onChange={(event) => setSuggestionType(event.target.value)}
                className="h-10 rounded-md border border-slate-200 bg-white px-3 text-sm"
              >
                {['sightseeing', 'culture', 'food', 'adventure', 'relaxation', 'shopping', 'nightlife'].map((type) => (
                  <option key={type} value={type}>{type}</option>
                ))}
              </select>
              <Input
                placeholder="Activity name"
                value={suggestionTitle}
                onChange={(event) => setSuggestionTitle(event.target.value)}
                maxLength={255}
              />
              <Input
                type="number"
                min="0"
                placeholder={`Estimated cost (${currencyCode})`}
                value={suggestionCost}
                onChange={(event) => setSuggestionCost(event.target.value)}
              />
              <Textarea
                className="md:col-span-2"
                placeholder="Why should the group add this activity?"
                value={suggestionDescription}
                onChange={(event) => setSuggestionDescription(event.target.value)}
                maxLength={1000}
              />
              <Button
                onClick={handleSuggestionSubmit}
                disabled={isSuggesting || !suggestionTitle.trim() || !suggestionDescription.trim()}
                className="md:col-span-2 rounded-xl"
              >
                {isSuggesting ? 'Sharing idea...' : 'Suggest activity'}
              </Button>
            </div>
          ) : (
            <p className="text-sm text-slate-500">Add itinerary days before suggesting group activities.</p>
          )}

          <div className="space-y-3">
            {activitySuggestions.length === 0 ? (
              <p className="text-sm text-slate-500">No group activity ideas yet.</p>
            ) : (
              activitySuggestions.map((suggestion) => (
                <div key={suggestion.id} className="rounded-2xl border border-slate-200 p-4">
                  <div className="flex flex-wrap items-start justify-between gap-3">
                    <div>
                      <p className="font-semibold text-slate-900">{suggestion.activity_title}</p>
                      <p className="mt-1 text-xs text-slate-500">
                        Day {days.find((day) => day.id === suggestion.itinerary_day_id)?.day_number ?? '?'} · {suggestion.activity_type} · Suggested by {suggestion.suggested_by_email}
                      </p>
                    </div>
                    <span className="rounded-full bg-amber-50 px-2 py-1 text-xs text-amber-800">{formatCurrency(suggestion.estimated_cost, currencyCode)}</span>
                  </div>
                  <p className="mt-2 text-sm text-slate-700">{suggestion.description}</p>
                  <div className="mt-3 flex gap-2">
                    <Button
                      type="button"
                      size="sm"
                      variant={suggestion.user_vote === 1 ? 'default' : 'outline'}
                      aria-label={`Support ${suggestion.activity_title}`}
                      onClick={() => void handleVote(suggestion.id, 1)}
                    >
                      <ThumbsUp className="mr-1 h-4 w-4" /> {suggestion.support_votes}
                    </Button>
                    <Button
                      type="button"
                      size="sm"
                      variant={suggestion.user_vote === -1 ? 'default' : 'outline'}
                      aria-label={`Skip ${suggestion.activity_title}`}
                      onClick={() => void handleVote(suggestion.id, -1)}
                    >
                      <ThumbsDown className="mr-1 h-4 w-4" /> {suggestion.skip_votes}
                    </Button>
                  </div>
                </div>
              ))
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
                  <p className="mt-2 text-xs text-slate-500">{formatDateTime(comment.created_at)}</p>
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
            Live trip expenses
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl bg-amber-50 p-4">
              <p className="text-sm text-amber-800">Total recorded</p>
              <p className="mt-1 text-2xl font-semibold text-amber-950">{formatCurrency(expenseTotal, currencyCode)}</p>
            </div>
            <div className="rounded-xl bg-slate-50 p-4">
              <p className="text-sm text-slate-600">Trip budget</p>
              <p className="mt-1 text-2xl font-semibold text-slate-900">{formatCurrency(tripBudget, currencyCode)}</p>
            </div>
            <div className={`rounded-xl p-4 ${budgetRemaining < 0 ? 'bg-rose-50' : 'bg-emerald-50'}`}>
              <p className={`text-sm ${budgetRemaining < 0 ? 'text-rose-800' : 'text-emerald-800'}`}>
                {budgetRemaining < 0 ? 'Over budget' : 'Budget remaining'}
              </p>
              <p className={`mt-1 text-2xl font-semibold ${budgetRemaining < 0 ? 'text-rose-950' : 'text-emerald-950'}`}>
                {formatCurrency(Math.abs(budgetRemaining), currencyCode)}
              </p>
            </div>
          </div>
          <div>
            <div className="mb-1 flex justify-between text-xs text-slate-600">
              <span>Recorded spend</span>
              <span>{Math.round(tripBudget > 0 ? (expenseTotal / tripBudget) * 100 : 0)}% of budget</span>
            </div>
            <div
              role="progressbar"
              aria-label="Trip budget spent"
              aria-valuemin={0}
              aria-valuemax={100}
              aria-valuenow={Math.round(budgetUsage)}
              className="h-2.5 overflow-hidden rounded-full bg-slate-100"
            >
              <div
                className={`h-full rounded-full transition-all ${budgetRemaining < 0 ? 'bg-rose-500' : 'bg-emerald-500'}`}
                style={{ width: `${budgetUsage}%` }}
              />
            </div>
          </div>
          <div className="rounded-xl bg-slate-50 p-4">
            <p className="text-sm text-slate-600">Settlement balances</p>
            <p className="mt-1 text-sm text-slate-700">
              {expenseBalances.length === 0
                ? 'Everyone is settled'
                : 'Positive balances are owed back; negative balances are owed.'}
            </p>
          </div>
          {expenseBalances.length > 0 && (
            <div className="space-y-2">
              {expenseBalances.map((balance) => (
                <div key={balance.userId} className="flex items-center justify-between rounded-xl border border-slate-200 px-3 py-2 text-sm">
                  <span className="font-medium text-slate-700">{balance.name}</span>
                  <span className={balance.balance > 0 ? 'font-semibold text-emerald-700' : 'font-semibold text-rose-700'}>
                    {balance.balance > 0 ? 'gets back' : 'owes'} {formatCurrency(Math.abs(balance.balance), currencyCode)}
                  </span>
                </div>
              ))}
            </div>
          )}
          <div className="grid gap-3 md:grid-cols-2">
            <Input
              placeholder="Expense description"
              value={expenseDescription}
              onChange={(event) => setExpenseDescription(event.target.value)}
            />
            <Input
              placeholder="Amount"
              type="number"
              min="1"
              step="1"
              value={expenseAmount}
              onChange={(event) => setExpenseAmount(event.target.value)}
            />
          </div>
          <div className="space-y-2">
            <p className="text-sm font-medium text-slate-700">Split equally with</p>
            {expenseParticipants.length === 0 ? (
              <p className="text-xs text-slate-500">Only you are included. Invite a collaborator to share expenses.</p>
            ) : (
              <div className="grid gap-2 sm:grid-cols-2">
                {expenseParticipants.map((collaborator) => (
                  <label key={collaborator.user_id} className="flex items-center gap-2 rounded-lg border border-slate-200 px-3 py-2 text-sm text-slate-700">
                    <input
                      type="checkbox"
                      checked={expenseSplitWith.includes(collaborator.user_id)}
                      onChange={(event) => {
                        setExpenseSplitWith((current) => event.target.checked
                          ? [...new Set([...current, collaborator.user_id])]
                          : current.filter((id) => id !== collaborator.user_id));
                      }}
                    />
                    {collaborator.email}
                  </label>
                ))}
              </div>
            )}
          </div>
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
                    <span className="rounded-full bg-slate-100 px-2 py-1 text-xs text-slate-700">{formatCurrency(expense.amount, currencyCode)}</span>
                  </div>
                  <p className="text-sm text-slate-600">
                  Paid by {expense.paid_by_user_email || 'Unknown'} • Split between {[...new Set([expense.paid_by_user_id, ...expense.split_with].filter((id) => typeof id === 'number'))].length} people
                  </p>
                  <p className="text-xs text-slate-500">Share: {formatCurrency(expense.per_person_share, currencyCode)}</p>
                  <p className="mt-1 text-xs text-slate-400">{formatDateTime(expense.created_at)}</p>
                </div>
              ))
            )}
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
