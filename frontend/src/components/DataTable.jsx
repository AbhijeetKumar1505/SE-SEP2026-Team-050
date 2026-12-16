import { Table } from 'react-bootstrap'
import EmptyState from './EmptyState'

// columns = [{ header, cell: (row) => node }]. Rows need an `id`.
// `empty` says what is missing when there are no rows.
export default function DataTable({ columns, rows, empty = 'Nothing to show.' }) {
  if (!rows.length) return <EmptyState art="inbox">{empty}</EmptyState>
  return (
    <div className="table-wrap">
      <Table hover className="align-middle">
        <thead>
          <tr>
            {columns.map((c, i) => (
              <th key={i} scope="col">
                {c.header}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.id}>
              {columns.map((c, i) => (
                <td key={i}>{c.cell(r)}</td>
              ))}
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  )
}
