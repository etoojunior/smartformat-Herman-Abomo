import { Plus, Trash2, UserPlus } from 'lucide-react'
import { Input, Textarea, Select } from '../ui/FormFields'
import { Button } from '../ui/Button'
import { Badge } from '../ui/Badge'

export function DynamicForm({ fields = [], values = {}, onChange, errors = {} }) {
  const handleChange = (name, value) => onChange?.({ ...values, [name]: value })

  return (
    <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
      {fields.map((field) => {
        if (field.type === 'members_list') {
          return (
            <div key={field.name} className="md:col-span-2">
              <MembersListField field={field} value={values[field.name] || []} onChange={(val) => handleChange(field.name, val)} error={errors[field.name]} />
            </div>
          )
        }
        if (field.type === 'textarea') {
          return (
            <Textarea key={field.name} label={field.label} required={field.required} placeholder={field.placeholder} value={values[field.name] || ''} onChange={(e) => handleChange(field.name, e.target.value)} rows={3} error={errors[field.name]} className="md:col-span-2" />
          )
        }
        if (field.type === 'select') {
          return <Select key={field.name} label={field.label} required={field.required} options={field.options || []} value={values[field.name] || ''} onChange={(e) => handleChange(field.name, e.target.value)} error={errors[field.name]} />
        }
        return <Input key={field.name} label={field.label} required={field.required} placeholder={field.placeholder} value={values[field.name] || ''} onChange={(e) => handleChange(field.name, e.target.value)} error={errors[field.name]} />
      })}
    </div>
  )
}

function MembersListField({ field, value = [], onChange, error }) {
  const addMember = () => {
    const newMember = {}
    field.fields?.forEach(f => { newMember[f.name] = '' })
    onChange([...value, newMember])
  }
  const removeMember = (index) => onChange(value.filter((_, i) => i !== index))
  const updateMember = (index, subField, val) => onChange(value.map((m, i) => i === index ? { ...m, [subField]: val } : m))

  return (
    <div className="flex flex-col gap-3">
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
        <div className="flex items-center gap-2">
          <label className="text-sm font-bold text-slate-700 dark:text-slate-200">
            {field.label}{field.required && <span className="ml-1 text-red-500">*</span>}
          </label>
          <Badge variant="indigo">{value.length} membre{value.length > 1 ? 's' : ''}</Badge>
        </div>
        <Button variant="outline" size="sm" onClick={addMember} leftIcon={<UserPlus size={13} />}>Ajouter</Button>
      </div>

      {value.length === 0 ? (
        <button type="button" className="rounded-2xl border-2 border-dashed border-slate-200 p-6 text-center transition hover:border-blue-200 hover:bg-blue-50/60 dark:border-blue-400/10 dark:hover:border-blue-400/25 dark:hover:bg-blue-400/10" onClick={addMember}>
          <Plus size={18} className="mx-auto mb-2 text-slate-300 dark:text-slate-500" />
          <p className="text-sm font-medium text-slate-500 dark:text-slate-400">Cliquez pour ajouter un membre</p>
        </button>
      ) : (
        <div className="flex flex-col gap-3">
          {value.map((member, index) => (
            <div key={index} className="card p-4">
              <div className="mb-3 flex items-center justify-between">
                <span className="text-xs font-black uppercase tracking-wider text-slate-400 dark:text-slate-500">Membre {index + 1}</span>
                <button onClick={() => removeMember(index)} className="rounded-lg p-1.5 text-slate-400 transition hover:bg-red-50 hover:text-red-500 dark:hover:bg-red-500/10"><Trash2 size={14} /></button>
              </div>
              <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
                {field.fields?.map(subField => (
                  <Input key={subField.name} label={subField.label} placeholder={subField.placeholder} value={member[subField.name] || ''} onChange={(e) => updateMember(index, subField.name, e.target.value)} />
                ))}
              </div>
            </div>
          ))}
        </div>
      )}
      {error && <p className="text-xs font-medium text-red-500 dark:text-red-300">{error}</p>}
    </div>
  )
}
